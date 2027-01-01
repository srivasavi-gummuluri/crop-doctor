// Multilingual Voice Assistant (STT + Auto-Language TTS for EN / TE / HI)

const voiceButton = document.getElementById("voiceButton");
const voiceStatus = document.getElementById("voiceStatus");
const languageSelect = document.getElementById("language");
const problemBox = document.getElementById("problem");
const speakResponseButton = document.getElementById("speakResponseButton");
const stopSpeechButton = document.getElementById("stopSpeechButton");
const resultBox = document.getElementById("result");

const i18n = window.CropDoctorI18n;
const activePageLang = i18n ? i18n.getPageLang() : "en";
const voiceStrings = i18n ? i18n.getStrings(activePageLang) : null;

// Updated by script.js whenever the backend returns a detected response_language
window.lastResponseLanguage = activePageLang;
window.lastInputWasVoice = false;

const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

let recognition = null;

function getSpeechLocale(langCode) {
    if (i18n && i18n.SPEECH_LOCALES[langCode]) {
        return i18n.SPEECH_LOCALES[langCode];
    }
    return "en-IN";
}

function pickBestVoice(locale) {
    if (!("speechSynthesis" in window)) return null;
    const voices = window.speechSynthesis.getVoices() || [];
    const targetPrefix = locale.split("-")[0].toLowerCase();

    return (
        voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase()) ||
        voices.find((v) => v.lang.toLowerCase().startsWith(targetPrefix)) ||
        null
    );
}

function speakText(text, langCode) {
    const cleanText = (text || "").trim();

    if (!cleanText) {
        alert(voiceStrings ? voiceStrings.ttsEmpty : "No response available to read.");
        return;
    }

    if (!("speechSynthesis" in window)) {
        alert(
            voiceStrings
                ? voiceStrings.ttsUnsupported
                : "Text-to-speech is not supported in this browser."
        );
        return;
    }

    window.speechSynthesis.cancel();

    const locale = getSpeechLocale(langCode || activePageLang);
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.lang = locale;
    utterance.rate = 0.92;
    utterance.pitch = 1;

    const matchedVoice = pickBestVoice(locale);
    if (matchedVoice) {
        utterance.voice = matchedVoice;
    }

    window.speechSynthesis.speak(utterance);
}

window.speakCropResponse = speakText;

// Preload browser voices where supported
if ("speechSynthesis" in window && "onvoiceschanged" in window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = function () {
        window.speechSynthesis.getVoices();
    };
}

if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onstart = function () {
        if (voiceStatus) {
            voiceStatus.textContent = voiceStrings
                ? voiceStrings.voiceListening
                : "Listening... Please speak.";
        }
        if (voiceButton) {
            voiceButton.disabled = true;
        }
    };

    recognition.onresult = function (event) {
        const transcript = event.results[0][0].transcript;

        if (problemBox) {
            problemBox.value = transcript;
        }

        window.lastInputWasVoice = true;

        if (voiceStatus) {
            voiceStatus.textContent =
                (voiceStrings ? voiceStrings.voiceCaptured : "Speech captured: ") +
                transcript;
        }
    };

    recognition.onerror = function (event) {
        if (voiceStatus) {
            voiceStatus.textContent =
                (voiceStrings ? voiceStrings.voiceError : "Voice recognition error: ") +
                event.error;
        }
    };

    recognition.onend = function () {
        if (voiceButton) {
            voiceButton.disabled = false;
        }
    };
} else if (voiceStatus) {
    voiceStatus.textContent = voiceStrings
        ? voiceStrings.voiceUnsupported
        : "Speech recognition is not supported in this browser.";
}

if (voiceButton) {
    voiceButton.addEventListener("click", function () {
        if (!recognition) {
            alert(
                voiceStrings
                    ? voiceStrings.voiceAlertUnsupported
                    : "Please use a browser that supports speech recognition."
            );
            return;
        }

        const chosenLang = languageSelect ? languageSelect.value : activePageLang;
        recognition.lang = getSpeechLocale(chosenLang);
        recognition.start();
    });
}

if (problemBox) {
    problemBox.addEventListener("input", function () {
        // User manually typed or edited the message
        window.lastInputWasVoice = false;
    });
}

if (speakResponseButton) {
    speakResponseButton.addEventListener("click", function () {
        const text = resultBox ? resultBox.innerText : "";
        // Always speak in the language the user conveyed their problem in
        speakText(text, window.lastResponseLanguage || activePageLang);
    });
}

if (stopSpeechButton) {
    stopSpeechButton.addEventListener("click", function () {
        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }
    });
}
