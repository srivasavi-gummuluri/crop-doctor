// Dual-Mode Voice Engine:
// 1. Always records clean 16kHz mono WAV directly from the microphone (works in Chrome, Edge,
//    Brave, Firefox, VS Code Webview — NO browser Speech API dependency, NO ffmpeg needed!).
// 2. Runs browser Web Speech API in parallel ONLY as an optional live-caption helper;
//    if it throws "network" or is unsupported, recording continues silently and the WAV
//    audio is transcribed reliably via backend POST /api/transcribe.
// 3. Neural TTS (/api/tts) with seamless browser speechSynthesis fallback.

(function () {
  let activeAudio = null;
  const ttsBlobCache = {};

  let sessionActive = false;
  let recognition = null;
  let mediaStream = null;
  let audioCtx = null;
  let processorNode = null;
  let sourceNode = null;
  let rafId = null;
  let timerId = null;
  let silenceSince = null;
  let hadSpeechSound = false;
  let pcmChunks = [];
  let recordSampleRate = 48000;
  let finalBuffer = "";
  let interimBuffer = "";
  let seconds = 0;

  function stopAllAudio() {
    if (activeAudio) {
      try {
        activeAudio.pause();
        activeAudio.currentTime = 0;
      } catch {}
      activeAudio = null;
    }
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    window.dispatchEvent(new CustomEvent("cd-audio-stopped"));
  }

  function pickVoice(locale) {
    if (!("speechSynthesis" in window)) return null;
    const voices = window.speechSynthesis.getVoices() || [];
    const prefix = locale.split("-")[0].toLowerCase();
    return (
      voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(prefix)) ||
      null
    );
  }

  function fallbackBrowserTTS(text, lang, callbacks) {
    if (!("speechSynthesis" in window)) {
      callbacks?.onError?.("Text-to-speech unavailable.");
      callbacks?.onEnd?.();
      return;
    }
    const locale = window.CD_I18N.SPEECH_LOCALES[lang] || "en-IN";
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = locale;
    utter.rate = 0.94;
    const voice = pickVoice(locale);
    if (voice) utter.voice = voice;
    utter.onstart = () => callbacks?.onStart?.();
    utter.onend = () => callbacks?.onEnd?.();
    utter.onerror = () => callbacks?.onEnd?.();
    window.speechSynthesis.speak(utter);
  }

  async function speakText(rawText, lang, callbacks) {
    const cleaned = (rawText || "")
      .replace(/[#*_`•]+/g, " ")
      .replace(/[🌱🔍⚠️🌿📌📅🌾💧🌡️🌧️💨🩺📷📋]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
    if (!cleaned) return;

    stopAllAudio();
    callbacks?.onLoading?.();

    const apiBase = window.location.protocol === "file:" ? "http://127.0.0.1:8000" : "";
    const cacheKey = `${lang}:${cleaned}`;

    try {
      let url = ttsBlobCache[cacheKey];
      if (!url) {
        const resp = await fetch(`${apiBase}/api/tts`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: cleaned, lang }),
        });
        if (!resp.ok) throw new Error("TTS fallback");
        const blob = await resp.blob();
        if (blob.size < 100) throw new Error("Empty audio");
        url = URL.createObjectURL(blob);
        ttsBlobCache[cacheKey] = url;
      }

      const audio = new Audio(url);
      activeAudio = audio;
      audio.onplay = () => callbacks?.onStart?.();
      audio.onended = () => {
        activeAudio = null;
        callbacks?.onEnd?.();
      };
      audio.onerror = () => {
        activeAudio = null;
        fallbackBrowserTTS(cleaned, lang, callbacks);
      };
      await audio.play();
    } catch {
      fallbackBrowserTTS(cleaned, lang, callbacks);
    }
  }

  // Pure-JS 16kHz mono PCM16 WAV encoder (zero external deps, zero ffmpeg needed!)
  function mergeFloat32(chunks) {
    let totalLen = 0;
    for (const c of chunks) totalLen += c.length;
    const result = new Float32Array(totalLen);
    let offset = 0;
    for (const c of chunks) {
      result.set(c, offset);
      offset += c.length;
    }
    return result;
  }

  function downsampleTo16k(buffer, inputRate) {
    const targetRate = 16000;
    if (inputRate === targetRate) return buffer;
    const ratio = inputRate / targetRate;
    const newLen = Math.max(1, Math.round(buffer.length / ratio));
    const result = new Float32Array(newLen);
    for (let i = 0; i < newLen; i++) {
      const start = Math.floor(i * ratio);
      const end = Math.min(buffer.length, Math.floor((i + 1) * ratio));
      let sum = 0;
      let count = 0;
      for (let j = start; j < end; j++) {
        sum += buffer[j];
        count++;
      }
      result[i] = count > 0 ? sum / count : buffer[Math.min(start, buffer.length - 1)];
    }
    return result;
  }

  function encodeWavBlob(chunks, inputRate) {
    if (!chunks.length) return null;
    const merged = mergeFloat32(chunks);
    if (merged.length < 1600) return null;
    const samples = downsampleTo16k(merged, inputRate);
    const sampleRate = 16000;
    const byteLength = 44 + samples.length * 2;
    const buf = new ArrayBuffer(byteLength);
    const view = new DataView(buf);

    const writeStr = (off, str) => {
      for (let i = 0; i < str.length; i++) view.setUint8(off + i, str.charCodeAt(i));
    };

    writeStr(0, "RIFF");
    view.setUint32(4, 36 + samples.length * 2, true);
    writeStr(8, "WAVE");
    writeStr(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true); // PCM
    view.setUint16(22, 1, true); // Mono
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeStr(36, "data");
    view.setUint32(40, samples.length * 2, true);

    let offset = 44;
    for (let i = 0; i < samples.length; i++, offset += 2) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }

    return new Blob([view], { type: "audio/wav" });
  }

  function cleanupMic() {
    sessionActive = false;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (timerId) {
      clearInterval(timerId);
      timerId = null;
    }
    if (recognition) {
      try {
        recognition.onresult = null;
        recognition.onerror = null;
        recognition.onend = null;
        recognition.stop();
      } catch {}
      recognition = null;
    }
    if (processorNode) {
      try {
        processorNode.disconnect();
        processorNode.onaudioprocess = null;
      } catch {}
      processorNode = null;
    }
    if (sourceNode) {
      try {
        sourceNode.disconnect();
      } catch {}
      sourceNode = null;
    }
    if (mediaStream) {
      mediaStream.getTracks().forEach((tr) => tr.stop());
      mediaStream = null;
    }
    if (audioCtx) {
      audioCtx.close().catch(() => {});
      audioCtx = null;
    }
  }

  async function startRecognition(lang, strings, handlers) {
    cleanupMic();
    stopAllAudio();

    finalBuffer = "";
    interimBuffer = "";
    pcmChunks = [];
    silenceSince = null;
    hadSpeechSound = false;
    seconds = 0;
    sessionActive = true;

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      sessionActive = false;
      handlers.onError?.(strings.micDenied);
      return false;
    }

    try {
      mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          noiseSuppression: true,
          echoCancellation: true,
          autoGainControl: true,
        },
      });
    } catch {
      cleanupMic();
      handlers.onError?.(strings.micDenied);
      return false;
    }

    // Set up Web Audio recorder + live volume meter + silence auto-stop
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (AudioCtx) {
      try {
        audioCtx = new AudioCtx();
        recordSampleRate = audioCtx.sampleRate || 48000;
        sourceNode = audioCtx.createMediaStreamSource(mediaStream);
        const analyser = audioCtx.createAnalyser();
        analyser.fftSize = 256;
        sourceNode.connect(analyser);

        // Capture PCM samples continuously into pcmChunks
        processorNode = audioCtx.createScriptProcessor(4096, 1, 1);
        sourceNode.connect(processorNode);
        processorNode.connect(audioCtx.destination);
        processorNode.onaudioprocess = (ev) => {
          if (!sessionActive) return;
          const channel = ev.inputBuffer.getChannelData(0);
          pcmChunks.push(new Float32Array(channel));
        };

        const data = new Uint8Array(analyser.frequencyBinCount);
        const monitor = () => {
          if (!sessionActive || !audioCtx) return;
          analyser.getByteFrequencyData(data);
          const avg = data.reduce((a, b) => a + b, 0) / data.length;
          handlers.onLevel?.(Math.min(100, Math.round(avg * 2.2)));

          if (avg >= 12) {
            hadSpeechSound = true;
            silenceSince = null;
          } else if (hadSpeechSound && seconds >= 2) {
            if (!silenceSince) silenceSince = Date.now();
            else if (Date.now() - silenceSince > 2800) {
              const result = stopAndCapture();
              handlers.onAutoStop?.(result);
              return;
            }
          }
          rafId = requestAnimationFrame(monitor);
        };
        rafId = requestAnimationFrame(monitor);
      } catch {}
    }

    timerId = setInterval(() => {
      if (!sessionActive) return;
      seconds += 1;
      handlers.onTick?.(seconds);
      // Safety cap at 30 seconds per voice command
      if (seconds >= 30) {
        const result = stopAndCapture();
        handlers.onAutoStop?.(result);
      }
    }, 1000);

    // Optional live browser SpeechRecognition (if blocked with "network", DO NOT abort!)
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRec && window.location.protocol !== "file:") {
      try {
        recognition = new SpeechRec();
        recognition.lang = window.CD_I18N.SPEECH_LOCALES[lang] || "en-IN";
        recognition.continuous = true;
        recognition.interimResults = true;

        recognition.onresult = (event) => {
          if (!sessionActive) return;
          let interim = "";
          let finalChunk = "";
          for (let i = event.resultIndex; i < event.results.length; i++) {
            const piece = event.results[i][0].transcript;
            if (event.results[i].isFinal) finalChunk += piece + " ";
            else interim += piece;
          }
          if (finalChunk) {
            finalBuffer = (finalBuffer + " " + finalChunk).trim();
          }
          interimBuffer = interim;
          handlers.onTranscript?.(finalBuffer, interimBuffer);
        };

        recognition.onerror = (ev) => {
          // IMPORTANT: On "network" or "service-not-allowed", keep WAV recording alive!
          // Backend POST /api/transcribe will convert the captured microphone audio.
          if (ev.error === "not-allowed") {
            cleanupMic();
            handlers.onError?.(strings.micDenied);
            return;
          }
          if (recognition) {
            try {
              recognition.onresult = null;
              recognition.onerror = null;
              recognition.onend = null;
              recognition.stop();
            } catch {}
            recognition = null;
          }
          if (sessionActive) {
            handlers.onLiveFallback?.();
          }
        };

        recognition.onend = () => {
          recognition = null;
        };

        recognition.start();
      } catch {
        recognition = null;
      }
    } else {
      handlers.onLiveFallback?.();
    }

    handlers.onStart?.();
    return true;
  }

  function stopAndCapture() {
    const text = (finalBuffer || interimBuffer).trim();
    const rate = recordSampleRate;
    const chunks = pcmChunks.slice();
    cleanupMic();
    const wavBlob = encodeWavBlob(chunks, rate);
    pcmChunks = [];
    return { text, wavBlob };
  }

  function cancelRecognition() {
    cleanupMic();
    finalBuffer = "";
    interimBuffer = "";
    pcmChunks = [];
  }

  if ("speechSynthesis" in window && "onvoiceschanged" in window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
  }

  window.CD_VOICE = {
    speakText,
    stopAllAudio,
    startRecognition,
    stopAndCapture,
    cancelRecognition,
  };
})();
