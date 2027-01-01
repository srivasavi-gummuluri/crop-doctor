// Crop Doctor — Full Multilingual Dashboard App (EN / TE / HI)
// Includes all 10 pages, full-image 4x4 A-J reports, smart Voice Assistant + 4-layer NLP,
// History/Compare/Timeline, Live Weather, Prevention, Reminders, Expert Consult & Settings.

(function () {
  const I18N = window.CD_I18N;
  const VOICE = window.CD_VOICE;
  const LANG = I18N.getPageLang();
  const T = I18N.t(LANG);
  const API_BASE =
    window.location.protocol === "file:" ? "http://127.0.0.1:8000" : "";

  const NAV_ITEMS = [
    { id: "dashboard", icon: "🏠" },
    { id: "analyze", icon: "🔬" },
    { id: "voice", icon: "🎤" },
    { id: "upload", icon: "📷" },
    { id: "history", icon: "📋" },
    { id: "weather", icon: "🌦️" },
    { id: "prevention", icon: "🛡️" },
    { id: "reminders", icon: "⏰" },
    { id: "expert", icon: "👨‍🌾" },
    { id: "settings", icon: "⚙️" },
  ];

  const PLANT_PARTS = [
    { id: "leaf", en: "Leaves", te: "ఆకులు", hi: "पत्ते" },
    { id: "stem", en: "Stem", te: "కాండం", hi: "तना" },
    { id: "fruit", en: "Fruit / Pod", te: "కాయ / పండు", hi: "फल / फली" },
    { id: "root", en: "Roots", te: "వేర్లు", hi: "जड़ें" },
    { id: "whole", en: "Whole Plant", te: "మొత్తం మొక్క", hi: "पूरा पौधा" },
  ];

  // App State
  const state = {
    tab: sessionStorage.getItem("cd_tab") || "dashboard",
    mobileMenu: false,
    farmerName: localStorage.getItem("cd_farmer_name") || "",
    selectedDistrict: localStorage.getItem("cd_district") || "",
    health: null,
    districts: [],
    crops: [],
    tips: [],
    reports: [],
    timeline: [],
    reminders: [],
    expertRequests: [],
    weather: null,
    weatherError: "",
    weatherLoading: false,
    // Analyze state
    selectedFile: null,
    previewUrl: "",
    cameraStream: null,
    cameraOpen: false,
    analyzing: false,
    analyzeError: "",
    activeReport: null,
    showRegions: true,
    form: {
      crop_hint: "",
      crop_age: "",
      plant_part: "leaf",
      symptoms: "",
      previous_treatment: "",
      farmer_notes: "",
    },
    // Voice state
    voiceState: "idle",
    autoSpeak: true,
    micError: "",
    micSeconds: 0,
    micLevel: 0,
    draftMsg: "",
    interimMsg: "",
    conversationId: null,
    latestSpeech: null,
    chatMessages: [],
    // History state
    searchQuery: "",
    compareMode: false,
    compareIds: [],
    compareData: null,
    modalReport: null,
    // Expert prefill
    expertPrefill: { crop: "", question: "", reportId: null },
    // Toast
    toast: null,
  };

  let toastTimer = null;

  // --- Safe DOM Builder ---
  function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") node.className = v;
      else if (k === "style" && typeof v === "object") Object.assign(node.style, v);
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2).toLowerCase(), v);
      else if (k === "value") node.value = v;
      else if (k === "checked") node.checked = Boolean(v);
      else if (k === "disabled") node.disabled = Boolean(v);
      else node.setAttribute(k, v === true ? "" : String(v));
    }
    const list = Array.isArray(children) ? children : [children];
    for (const child of list) {
      if (child === null || child === undefined || child === false) continue;
      node.appendChild(typeof child === "string" || typeof child === "number" ? document.createTextNode(String(child)) : child);
    }
    return node;
  }

  function loc(obj, base) {
    return obj?.[`${base}_${LANG}`] || obj?.[`${base}_en`] || obj?.[`${base}_te`] || obj?.[`${base}_hi`] || "";
  }

  function formatApiError(data, fallback) {
    if (!data || !data.detail) return fallback;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
    return fallback;
  }

  async function apiFetch(path, opts = {}) {
    const resp = await fetch(`${API_BASE}${path}`, opts);
    const text = await resp.text();
    let data = {};
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      throw new Error("Server returned invalid JSON.");
    }
    if (!resp.ok) throw new Error(formatApiError(data, `Request failed (${resp.status})`));
    return data;
  }

  function notify(msg, isError = false) {
    state.toast = { msg, isError };
    if (toastTimer) clearTimeout(toastTimer);
    render();
    toastTimer = setTimeout(() => {
      state.toast = null;
      render();
    }, 3400);
  }

  function setTab(tab) {
    stopCamera();
    if (tab !== "voice") VOICE.cancelRecognition();
    state.tab = tab;
    state.mobileMenu = false;
    sessionStorage.setItem("cd_tab", tab);
    window.scrollTo({ top: 0, behavior: "smooth" });
    render();
  }

  function stopCamera() {
    if (state.cameraStream) {
      state.cameraStream.getTracks().forEach((t) => t.stop());
      state.cameraStream = null;
    }
    state.cameraOpen = false;
  }

  // --- Data Loaders ---
  async function loadInitial() {
    try {
      const [h, d, c, tp] = await Promise.allSettled([
        apiFetch("/api/health"),
        apiFetch("/api/districts"),
        apiFetch("/api/crops"),
        apiFetch("/api/tips"),
      ]);
      if (h.status === "fulfilled") state.health = h.value;
      if (d.status === "fulfilled") state.districts = d.value.districts || [];
      if (c.status === "fulfilled") state.crops = c.value.crops || [];
      if (tp.status === "fulfilled") state.tips = tp.value.tips || [];
    } catch {}
    await refreshRecords();
    if (state.selectedDistrict) {
      fetchWeather({ district: state.selectedDistrict });
    }
    render();
  }

  async function refreshRecords() {
    try {
      const q = state.searchQuery ? `?search=${encodeURIComponent(state.searchQuery)}` : "";
      const [rep, tl, rem, exp] = await Promise.allSettled([
        apiFetch(`/api/reports${q}`),
        apiFetch("/api/timeline"),
        apiFetch("/api/reminders"),
        apiFetch("/api/expert-consult"),
      ]);
      if (rep.status === "fulfilled") state.reports = rep.value.reports || [];
      if (tl.status === "fulfilled") state.timeline = tl.value.events || [];
      if (rem.status === "fulfilled") state.reminders = rem.value.reminders || [];
      if (exp.status === "fulfilled") state.expertRequests = exp.value.requests || [];
    } catch {}
  }

  async function fetchWeather(params) {
    state.weatherLoading = true;
    state.weatherError = "";
    render();
    try {
      const qs = new URLSearchParams();
      if (params.district) qs.set("district", params.district);
      if (params.location) qs.set("location", params.location);
      if (params.lat != null && params.lon != null) {
        qs.set("lat", params.lat);
        qs.set("lon", params.lon);
      }
      state.weather = await apiFetch(`/api/weather?${qs.toString()}`);
    } catch (e) {
      state.weather = null;
      state.weatherError = e.message;
    } finally {
      state.weatherLoading = false;
      render();
    }
  }

  function requestGpsWeather() {
    if (!navigator.geolocation) {
      notify("Geolocation not supported in this browser.", true);
      return;
    }
    state.weatherLoading = true;
    render();
    navigator.geolocation.getCurrentPosition(
      (pos) => fetchWeather({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      () => {
        state.weatherLoading = false;
        state.weatherError = "Location permission denied. Please pick a district or enter a city.";
        render();
      },
      { timeout: 8000 }
    );
  }

  // --- Shared VoicePlayer Widget ---
  function buildVoicePlayer(text, langCode) {
    const statusSpan = el("span", { style: { fontSize: "12px", fontWeight: "700", color: "var(--cd-forest)" } }, `🔊 ${T.listen}`);
    const playBtn = el("button", {
      class: "btn btn-primary btn-sm",
      type: "button",
      onClick: () => {
        VOICE.speakText(text, langCode || LANG, {
          onLoading: () => (statusSpan.textContent = `⏳ ${T.preparingAudio}`),
          onStart: () => (statusSpan.textContent = `🔊 ${T.speaking}`),
          onEnd: () => (statusSpan.textContent = `🔊 ${T.listen}`),
          onError: (m) => (statusSpan.textContent = m),
        });
      },
    }, `▶ ${T.listen}`);

    const stopBtn = el("button", {
      class: "btn btn-ghost btn-sm",
      type: "button",
      onClick: () => {
        VOICE.stopAllAudio();
        statusSpan.textContent = `🔊 ${T.listen}`;
      },
    }, `⏹ ${T.stop}`);

    return el("div", { class: "voice-player" }, [
      statusSpan,
      el("div", { style: { display: "flex", gap: "6px" } }, [playBtn, stopBtn]),
    ]);
  }

  // --- Full A-J Report Card ---
  function buildReportCard(report) {
    const sections = report[`sections_${LANG}`] || report.sections_en || {};
    const friendly = report[`farmer_friendly_${LANG}`] || report.farmer_friendly_en || [];
    const stageTip = report[`stage_tip_${LANG}`] || report.stage_tip_en || "";
    const ajLabels = I18N.AJ_LABELS[LANG] || I18N.AJ_LABELS.en;
    const sevClass = report.severity === "high" ? "badge-high" : report.severity === "moderate" ? "badge-moderate" : "badge-low";
    const ratios = report.image_ratios || {};

    const reportSpeechText = [
      loc(report, "disease_name"),
      ...friendly,
      sections.D_immediate_actions || "",
    ].join(". ");

    const scanContainer = report.image_data_url
      ? el("div", { style: { display: "flex", flexDirection: "column", gap: "10px", alignItems: "flex-start" } }, [
          el("div", { class: "scan-wrap" }, [
            el("img", { src: report.image_data_url, alt: "Scanned crop" }),
            ...(state.showRegions
              ? (report.regions || []).map((r) =>
                  el(
                    "div",
                    {
                      class: "scan-box",
                      style: {
                        left: `${r.x}%`,
                        top: `${r.y}%`,
                        width: `${r.w}%`,
                        height: `${r.h}%`,
                      },
                    },
                    [el("span", { class: "scan-tag" }, `${r.label} ${r.ratio}%`)]
                  )
                )
              : []),
          ]),
          el(
            "button",
            {
              class: "btn btn-soft btn-sm",
              type: "button",
              onClick: () => {
                state.showRegions = !state.showRegions;
                render();
              },
            },
            state.showRegions ? T.hideOverlay : T.showOverlay
          ),
        ])
      : null;

    const ratioBar = (label, val, color) =>
      el("div", { class: "ratio-bar" }, [
        el("span", { style: { width: "120px" } }, label),
        el("div", { class: "ratio-track" }, [
          el("div", { class: "ratio-fill", style: { width: `${Math.min(100, val || 0)}%`, background: color } }),
        ]),
        el("span", { style: { width: "44px", textAlign: "right", fontWeight: "700" } }, `${val || 0}%`),
      ]);

    return el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "16px" } }, [
      el("div", { class: "section-head", style: { marginBottom: "0" } }, [
        el("div", {}, [
          el("h2", { style: { fontSize: "20px" } }, loc(report, "disease_name")),
          el("p", { class: "page-sub" }, `${loc(report, "crop_name")} · ${report.created_at || ""}`),
        ]),
        el("div", { style: { display: "flex", gap: "6px", flexWrap: "wrap" } }, [
          el("span", { class: `badge ${sevClass}` }, String(report.severity || "low").toUpperCase()),
          el("span", { class: "badge badge-soft" }, `${T.confidenceLabel}: ${Math.round((report.confidence || 0) * 100)}%`),
          el("span", { class: "badge badge-soft" }, `${T.affectedLabel}: ${report.affected_pct || 0}%`),
        ]),
      ]),

      el("div", { class: "banner banner-warn" }, [el("span", {}, "⚠️"), el("span", {}, T.disclaimer)]),

      el("div", { class: "grid-2" }, [
        scanContainer || el("div", { class: "empty-state" }, "No image preview"),
        el("div", { style: { display: "flex", flexDirection: "column", gap: "10px" } }, [
          el("div", { class: "stat-box" }, [
            el("div", { style: { fontWeight: "700", marginBottom: "6px" } }, T.friendlyTitle),
            el(
              "ul",
              { style: { paddingLeft: "18px", fontSize: "13.5px" } },
              friendly.map((item) => el("li", {}, item))
            ),
          ]),
          el("div", { class: "stat-box" }, [
            ratioBar("Healthy Green", ratios.healthy_green_pct, "#16a34a"),
            ratioBar("Yellow / Pale", ratios.yellow_pct, "#eab308"),
            ratioBar("Brown / Necrotic", ratios.brown_pct, "#a16207"),
            ratioBar("Dark Spots", ratios.dark_spot_pct, "#374151"),
            ratioBar("White Patches", ratios.white_patch_pct, "#94a3b8"),
          ]),
        ]),
      ]),

      stageTip ? el("div", { class: "banner banner-info" }, [el("span", {}, "📅"), el("span", {}, stageTip)]) : null,

      buildVoicePlayer(reportSpeechText, LANG),

      el(
        "div",
        { class: "aj-grid" },
        Object.keys(ajLabels).map((k) =>
          el("div", { class: "aj-item" }, [
            el("h4", {}, ajLabels[k]),
            el("p", {}, sections[k] || "—"),
          ])
        )
      ),

      el("div", { style: { display: "flex", flexWrap: "wrap", gap: "8px" } }, [
        el(
          "button",
          {
            class: "btn btn-soft btn-sm",
            type: "button",
            onClick: async () => {
              try {
                await apiFetch("/api/reminders", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    report_id: report.id,
                    title_en: `${report.crop_name_en}: ${report.disease_name_en}`,
                    title_te: `${report.crop_name_te}: ${report.disease_name_te}`,
                    title_hi: `${report.crop_name_hi}: ${report.disease_name_hi}`,
                    due_date: new Date(Date.now() + 86400000 * 2).toISOString().slice(0, 10),
                    notes_te: sections.D_immediate_actions || "",
                  }),
                });
                await refreshRecords();
                notify("Reminder saved!");
              } catch (err) {
                notify(err.message || "Unable to save reminder.", true);
              }
            },
          },
          `⏰ ${T.saveReminder}`
        ),
        el(
          "button",
          {
            class: "btn btn-soft btn-sm",
            type: "button",
            onClick: async () => {
              try {
                await apiFetch("/api/timeline", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    crop_name_en: report.crop_name_en,
                    crop_name_te: report.crop_name_te,
                    crop_name_hi: report.crop_name_hi,
                    title_en: `Checkup: ${report.disease_name_en}`,
                    title_te: `పరిశీలన: ${report.disease_name_te}`,
                    title_hi: `जांच: ${report.disease_name_hi}`,
                    details_te: friendly[0] || "",
                    severity: report.severity,
                    report_id: report.id,
                  }),
                });
                await refreshRecords();
                notify("Added to Timeline!");
              } catch (err) {
                notify(err.message || "Unable to add to timeline.", true);
              }
            },
          },
          `📅 ${T.addTimeline}`
        ),
        el(
          "button",
          {
            class: "btn btn-primary btn-sm",
            type: "button",
            onClick: () => {
              state.expertPrefill = {
                crop: loc(report, "crop_name"),
                question: `${loc(report, "crop_name")}: ${loc(report, "disease_name")}`,
                reportId: report.id,
              };
              state.modalReport = null;
              setTab("expert");
            },
          },
          `👨‍🌾 ${T.consultExpert}`
        ),
      ]),
    ]);
  }

  // --- Pages ---

  function renderDashboard() {
    const greeting = `${T.welcomeHello}, ${state.farmerName || T.farmerDefault}!`;
    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px" } }, [
      el("div", { class: "cd-card hero" }, [
        el("h1", {}, `🌱 ${greeting}`),
        el("p", {}, T.heroSub),
        el("div", { class: "hero-actions" }, [
          el("button", { class: "btn btn-white", type: "button", onClick: () => setTab("analyze") }, `🔬 ${T.ctaAnalyze}`),
          el("button", { class: "btn btn-white", type: "button", onClick: () => setTab("voice") }, `🎤 ${T.ctaVoice}`),
          el("button", { class: "btn btn-soft", type: "button", onClick: () => setTab("weather") }, `🌦️ ${T.ctaWeather}`),
        ]),
      ]),

      el("div", { class: "grid-4" }, [
        el("div", { class: "cd-card stat-box" }, [
          el("div", { class: "stat-label" }, T.nav.history),
          el("div", { class: "stat-val" }, String(state.reports.length)),
        ]),
        el("div", { class: "cd-card stat-box" }, [
          el("div", { class: "stat-label" }, T.nav.reminders),
          el("div", { class: "stat-val" }, String(state.reminders.filter((r) => !r.completed).length)),
        ]),
        el("div", { class: "cd-card stat-box" }, [
          el("div", { class: "stat-label" }, T.timelineTitle),
          el("div", { class: "stat-val" }, String(state.timeline.length)),
        ]),
        el("div", { class: "cd-card stat-box" }, [
          el("div", { class: "stat-label" }, T.weatherTitle),
          el("div", { class: "stat-val" }, state.weather?.current?.temp_c != null ? `${state.weather.current.temp_c}°C` : "—"),
        ]),
      ]),

      el("div", { class: "grid-2" }, [
        el("div", { class: "cd-card" }, [
          el("div", { class: "section-head" }, [
            el("h2", {}, `📋 ${T.recentReports}`),
            el("button", { class: "btn btn-soft btn-sm", type: "button", onClick: () => setTab("history") }, T.nav.history),
          ]),
          state.reports.length === 0
            ? el("div", { class: "empty-state" }, T.noReports)
            : el(
                "div",
                { style: { display: "flex", flexDirection: "column", gap: "10px" } },
                state.reports.slice(0, 3).map((r) =>
                  el("div", { class: "stat-box", style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px" } }, [
                    el("div", {}, [
                      el("div", { style: { fontWeight: "700" } }, loc(r, "disease_name")),
                      el("div", { style: { fontSize: "12px", color: "var(--cd-muted)" } }, `${loc(r, "crop_name")} · ${r.created_at || ""}`),
                    ]),
                    el("button", { class: "btn btn-primary btn-sm", type: "button", onClick: () => { state.modalReport = r; render(); } }, T.openReport),
                  ])
                )
              ),
        ]),

        el("div", { class: "cd-card" }, [
          el("div", { class: "section-head" }, [
            el("h2", {}, `🌦️ ${T.weatherTitle}`),
            el("button", { class: "btn btn-soft btn-sm", type: "button", onClick: () => requestGpsWeather() }, T.useGps),
          ]),
          state.weather
            ? el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } }, [
                el("div", { style: { fontWeight: "700", fontSize: "15px" } }, `${loc(state.weather, "district")} — ${loc(state.weather.current, "condition")}`),
                el("div", { class: "grid-2" }, [
                  el("div", { class: "stat-box" }, [el("div", { class: "stat-label" }, T.temp), el("div", { style: { fontWeight: "800" } }, `${state.weather.current.temp_c ?? "—"}°C`)]),
                  el("div", { class: "stat-box" }, [el("div", { class: "stat-label" }, T.humidity), el("div", { style: { fontWeight: "800" } }, `${state.weather.current.humidity ?? "—"}%`)]),
                ]),
                state.weather.risk_alerts?.[0]
                  ? el("div", { class: "banner banner-info" }, [el("span", {}, "🛡️"), el("span", {}, loc(state.weather.risk_alerts[0], "body"))])
                  : null,
              ])
            : el("div", { class: "empty-state" }, state.weatherError || T.weatherPrompt),
        ]),
      ]),

      el("div", { class: "cd-card" }, [
        el("div", { class: "section-head" }, [
          el("h2", {}, `🛡️ ${T.preventionTitle}`),
          el("button", { class: "btn btn-soft btn-sm", type: "button", onClick: () => setTab("prevention") }, "→"),
        ]),
        el(
          "div",
          { class: "grid-3" },
          state.tips.slice(0, 3).map((tip) =>
            el("div", { class: "stat-box" }, [
              el("div", { style: { fontWeight: "700", marginBottom: "4px" } }, loc(tip, "title")),
              el("div", { style: { fontSize: "12.5px", color: "var(--cd-muted)" } }, loc(tip, "body")),
            ])
          )
        ),
      ]),
    ]);
  }

  function renderAnalyze() {
    const fileInput = el("input", {
      type: "file",
      accept: "image/jpeg,image/png,image/webp",
      style: { display: "none" },
      onChange: (e) => {
        const f = e.target.files?.[0];
        if (!f) return;
        state.selectedFile = f;
        state.activeReport = null;
        state.analyzeError = "";
        const reader = new FileReader();
        reader.onload = () => {
          state.previewUrl = String(reader.result);
          render();
        };
        reader.readAsDataURL(f);
      },
    });

    const videoEl = el("video", { playsinline: true, muted: true, style: { width: "100%", maxHeight: "340px", background: "#000", borderRadius: "12px" } });
    if (state.cameraOpen && state.cameraStream) {
      setTimeout(() => {
        videoEl.srcObject = state.cameraStream;
        videoEl.play().catch(() => {});
      }, 30);
    }

    const openCamera = async () => {
      try {
        state.cameraStream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" } },
          audio: false,
        });
        state.cameraOpen = true;
        state.analyzeError = "";
        render();
      } catch {
        state.analyzeError = "Camera unavailable. Please upload a photo instead.";
        render();
      }
    };

    const captureFrame = () => {
      const canvas = document.createElement("canvas");
      canvas.width = videoEl.videoWidth || 640;
      canvas.height = videoEl.videoHeight || 480;
      canvas.getContext("2d").drawImage(videoEl, 0, 0, canvas.width, canvas.height);
      const dataUrl = canvas.toDataURL("image/jpeg", 0.9);
      canvas.toBlob(
        (blob) => {
          if (!blob) return;
          state.selectedFile = new File([blob], `crop_${Date.now()}.jpg`, { type: "image/jpeg" });
          state.previewUrl = dataUrl;
          state.activeReport = null;
          stopCamera();
          render();
        },
        "image/jpeg",
        0.9
      );
    };

    const runAnalyze = async () => {
      if (!state.selectedFile) {
        state.analyzeError = "Please upload or capture a crop photo first.";
        render();
        return;
      }
      state.analyzing = true;
      state.analyzeError = "";
      render();
      try {
        const fd = new FormData();
        fd.append("image", state.selectedFile);
        fd.append("plant_part", state.form.plant_part);
        fd.append("crop_hint", state.form.crop_hint);
        fd.append("crop_age", state.form.crop_age);
        fd.append("symptoms", state.form.symptoms);
        fd.append("previous_treatment", state.form.previous_treatment);
        fd.append("farmer_notes", state.form.farmer_notes);
        fd.append("district", state.selectedDistrict);
        fd.append("language", LANG);
        state.activeReport = await apiFetch("/api/analyze", { method: "POST", body: fd });
        await refreshRecords();
        notify("Analysis complete!");
      } catch (e) {
        state.analyzeError = e.message;
      } finally {
        state.analyzing = false;
        render();
      }
    };

    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px" } }, [
      el("div", {}, [
        el("h1", { class: "page-title" }, state.tab === "upload" ? T.uploadTitle : T.analyzeTitle),
        el("p", { class: "page-sub" }, T.analyzeSub),
      ]),

      el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "16px" } }, [
        fileInput,
        state.cameraOpen
          ? el("div", { style: { display: "flex", flexDirection: "column", gap: "10px" } }, [
              videoEl,
              el("div", { style: { display: "flex", gap: "8px", justifyContent: "center" } }, [
                el("button", { class: "btn btn-primary", type: "button", onClick: captureFrame }, `📸 ${T.captureBtn}`),
                el("button", { class: "btn btn-ghost", type: "button", onClick: () => { stopCamera(); render(); } }, T.closeBtn),
              ]),
            ])
          : state.previewUrl
          ? el("div", { style: { display: "flex", flexDirection: "column", alignItems: "center", gap: "10px" } }, [
              el("img", { src: state.previewUrl, alt: "Preview", style: { maxHeight: "280px", maxWidth: "100%", borderRadius: "12px", border: "1px solid var(--cd-border)" } }),
              el("button", { class: "btn btn-danger btn-sm", type: "button", onClick: () => { state.selectedFile = null; state.previewUrl = ""; state.activeReport = null; render(); } }, T.removePhoto),
            ])
          : el("div", { class: "grid-2" }, [
              el("button", { class: "upload-box", type: "button", onClick: () => fileInput.click() }, [
                el("span", { style: { fontSize: "28px" } }, "📤"),
                el("strong", {}, T.uploadPhoto),
              ]),
              el("button", { class: "upload-box", type: "button", onClick: openCamera }, [
                el("span", { style: { fontSize: "28px" } }, "📷"),
                el("strong", {}, T.captureCamera),
              ]),
            ]),

        el("div", { class: "grid-2" }, [
          el("div", { class: "field" }, [
            el("label", {}, T.cropLabel),
            el(
              "select",
              { class: "select", value: state.form.crop_hint, onChange: (e) => (state.form.crop_hint = e.target.value) },
              [
                el("option", { value: "" }, T.selectCrop),
                ...state.crops.map((c) => el("option", { value: c.id }, `${loc(c, "name")} (${c.name_en})`)),
              ]
            ),
          ]),
          el("div", { class: "field" }, [
            el("label", {}, T.cropAgeLabel),
            el("input", { class: "input", type: "number", min: 1, max: 3650, value: state.form.crop_age, onInput: (e) => (state.form.crop_age = e.target.value) }),
          ]),
        ]),

        el("div", { class: "field" }, [
          el("label", {}, T.plantPartLabel),
          el(
            "div",
            { class: "chips" },
            PLANT_PARTS.map((pp) =>
              el(
                "button",
                {
                  type: "button",
                  class: `chip ${state.form.plant_part === pp.id ? "active" : ""}`,
                  onClick: () => {
                    state.form.plant_part = pp.id;
                    render();
                  },
                },
                pp[LANG] || pp.en
              )
            )
          ),
        ]),

        el("div", { class: "field" }, [
          el("label", {}, T.symptomsLabel),
          el("textarea", { class: "textarea", value: state.form.symptoms, onInput: (e) => (state.form.symptoms = e.target.value) }),
        ]),

        el("div", { class: "grid-2" }, [
          el("div", { class: "field" }, [
            el("label", {}, T.prevTreatLabel),
            el("input", { class: "input", value: state.form.previous_treatment, onInput: (e) => (state.form.previous_treatment = e.target.value) }),
          ]),
          el("div", { class: "field" }, [
            el("label", {}, T.notesLabel),
            el("input", { class: "input", value: state.form.farmer_notes, onInput: (e) => (state.form.farmer_notes = e.target.value) }),
          ]),
        ]),

        state.analyzeError ? el("div", { class: "banner banner-error" }, [el("span", {}, "⚠️"), el("span", {}, state.analyzeError)]) : null,

        el("button", { class: "btn btn-primary btn-full", type: "button", disabled: state.analyzing || !state.selectedFile, onClick: runAnalyze }, state.analyzing ? `⏳ ${T.analyzingBtn}` : `🔬 ${T.analyzeBtn}`),
      ]),

      state.activeReport ? buildReportCard(state.activeReport) : null,
    ]);
  }

  function renderVoice() {
    const sendChat = async (text, confirmedText) => {
      const msg = (text || "").trim();
      if (!msg || state.voiceState === "processing") return;
      if (state.voiceState === "listening") {
        VOICE.cancelRecognition();
      }
      state.voiceState = "processing";
      state.micError = "";
      render();
      try {
        const res = await apiFetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: msg,
            conversation_id: state.conversationId,
            language: LANG,
            district: state.selectedDistrict,
            confirmed_text: confirmedText || null,
          }),
        });
        state.conversationId = res.conversation_id;
        state.latestSpeech = res.speech_analysis;
        state.chatMessages.push({
          role: "user",
          text: res.speech_analysis.corrected_text || msg,
          lang: res.response_language || LANG,
        });
        state.chatMessages.push({
          role: "assistant",
          text: res.reply,
          lang: res.response_language || LANG,
          layers: res.layers_used || [],
          quick: res.quick_replies || [],
        });
        state.draftMsg = "";
        state.interimMsg = "";
        await refreshRecords();

        if (state.autoSpeak && res.reply) {
          VOICE.speakText(res.reply, res.response_language || LANG);
        }
      } catch (e) {
        state.micError = e.message;
      } finally {
        state.voiceState = "idle";
        render();
      }
    };

    const processVoiceCapture = async (captured) => {
      const browserText = (captured?.text || state.draftMsg || "").trim();
      const wavBlob = captured?.wavBlob || null;

      if (browserText) {
        state.draftMsg = browserText;
        await sendChat(browserText);
        return;
      }

      if (!wavBlob) {
        state.voiceState = "idle";
        state.micError = T.noSpeech;
        render();
        return;
      }

      // Fallback: transcribe real microphone WAV on backend (bypasses browser "network" STT error!)
      state.voiceState = "processing";
      state.micError = "";
      render();

      try {
        const fd = new FormData();
        fd.append("audio", wavBlob, "voice.wav");
        fd.append("language", LANG);
        const res = await apiFetch("/api/transcribe", {
          method: "POST",
          body: fd,
        });
        const text = (res.text || "").trim();
        if (!text) {
          state.voiceState = "idle";
          state.micError = T.noSpeech;
          render();
          return;
        }
        state.draftMsg = text;
        state.voiceState = "idle";
        await sendChat(text);
      } catch (err) {
        state.voiceState = "idle";
        state.micError = err.message || T.noSpeech;
        render();
      }
    };

    const toggleMic = async () => {
      if (state.voiceState === "listening") {
        const captured = VOICE.stopAndCapture();
        state.voiceState = "idle";
        await processVoiceCapture(captured);
        return;
      }

      state.micError = "";
      state.micSeconds = 0;
      state.micLevel = 0;
      state.draftMsg = "";
      state.interimMsg = "";
      await VOICE.startRecognition(LANG, T, {
        onStart: () => {
          state.voiceState = "listening";
          render();
        },
        onLiveFallback: () => {
          // Silently continue recording microphone WAV — backend will transcribe it!
          const lbl = document.getElementById("cd-mic-status");
          if (lbl && state.voiceState === "listening") {
            lbl.textContent = `${T.micListening} ${state.micSeconds}s`;
          }
        },
        onTick: (sec) => {
          if (state.voiceState !== "listening") return;
          state.micSeconds = sec;
          const lbl = document.getElementById("cd-mic-status");
          if (lbl) lbl.textContent = `${T.micListening} ${sec}s`;
        },
        onLevel: (lvl) => {
          if (state.voiceState !== "listening") return;
          state.micLevel = lvl;
          const fill = document.getElementById("cd-meter-fill");
          if (fill) fill.style.width = `${lvl}%`;
        },
        onTranscript: (fin, intr) => {
          if (state.voiceState !== "listening") return;
          state.draftMsg = fin;
          state.interimMsg = intr;
          const box = document.getElementById("cd-live-transcript");
          if (box) box.textContent = `${fin} ${intr}`.trim();
        },
        onAutoStop: async (captured) => {
          state.voiceState = "idle";
          await processVoiceCapture(captured);
        },
        onError: (errMsg) => {
          state.voiceState = "idle";
          state.micError = errMsg;
          render();
        },
      });
    };

    const statusText =
      state.voiceState === "listening"
        ? `${T.micListening} ${state.micSeconds}s`
        : state.voiceState === "processing"
        ? T.micProcessing
        : T.micIdle;

    const layerLabels = I18N.LAYER_LABELS[LANG] || I18N.LAYER_LABELS.en;

    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px", maxWidth: "820px" } }, [
      el("div", { class: "section-head", style: { marginBottom: "0" } }, [
        el("div", {}, [
          el("h1", { class: "page-title" }, T.voiceTitle),
          el("p", { class: "page-sub" }, T.voiceSub),
        ]),
        el(
          "button",
          {
            class: `btn btn-sm ${state.autoSpeak ? "btn-soft" : "btn-ghost"}`,
            type: "button",
            onClick: () => {
              state.autoSpeak = !state.autoSpeak;
              if (!state.autoSpeak) VOICE.stopAllAudio();
              render();
            },
          },
          state.autoSpeak ? `🔊 ${T.autoVoiceOn}` : `🔇 ${T.autoVoiceOff}`
        ),
      ]),

      window.location.protocol === "file:"
        ? el("div", { class: "banner banner-error" }, [el("span", {}, "⚠️"), el("span", {}, T.fileProtoError)])
        : null,

      el("div", { class: "cd-card mic-card" }, [
        el(
          "button",
          {
            class: `mic-btn ${state.voiceState === "listening" ? "listening" : ""}`,
            type: "button",
            disabled: state.voiceState === "processing",
            onClick: toggleMic,
          },
          state.voiceState === "processing" ? "⏳" : state.voiceState === "listening" ? "⏹" : "🎤"
        ),
        el("div", { id: "cd-mic-status", style: { fontWeight: "700" } }, statusText),
        el("div", { class: "meter-track" }, [
          el("div", { id: "cd-meter-fill", class: "meter-fill", style: { width: `${state.micLevel}%` } }),
        ]),

        state.voiceState === "listening"
          ? el("div", { style: { display: "flex", flexDirection: "column", gap: "8px", alignItems: "center" } }, [
              el("div", { id: "cd-live-transcript", style: { fontSize: "13.5px", color: "var(--cd-forest)" } }, `${state.draftMsg} ${state.interimMsg}`.trim()),
              el("div", { style: { display: "flex", gap: "8px" } }, [
                el("button", { class: "btn btn-primary btn-sm", type: "button", onClick: toggleMic }, T.stopSend),
                el("button", { class: "btn btn-ghost btn-sm", type: "button", onClick: () => { VOICE.cancelRecognition(); state.voiceState = "idle"; render(); } }, T.cancel),
              ]),
            ])
          : null,

        state.micError ? el("div", { class: "banner banner-error", style: { textAlign: "left", maxWidth: "600px" } }, [el("span", {}, "⚠️"), el("span", {}, state.micError)]) : null,

        el(
          "div",
          { class: "chips", style: { justifyContent: "center" } },
          (T.quickPrompts || []).map((p) =>
            el("button", { class: "chip", type: "button", onClick: () => sendChat(p) }, p)
          )
        ),

        el(
          "form",
          {
            style: { display: "flex", gap: "8px", width: "100%", maxWidth: "620px", marginTop: "6px" },
            onSubmit: (e) => {
              e.preventDefault();
              sendChat(state.draftMsg);
            },
          },
          [
            el("input", {
              class: "input",
              placeholder: T.typePlaceholder,
              value: state.draftMsg,
              onInput: (e) => (state.draftMsg = e.target.value),
            }),
            el("button", { class: "btn btn-primary", type: "submit", disabled: state.voiceState === "processing" }, T.send),
          ]
        ),
      ]),

      state.latestSpeech
        ? el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "12px" } }, [
            el("div", { class: "grid-2" }, [
              el("div", { class: "stat-box" }, [
                el("div", { class: "stat-label" }, T.origText),
                el("div", { style: { fontWeight: "600" } }, state.latestSpeech.original_text),
              ]),
              el("div", { class: "stat-box", style: { background: "var(--cd-soft)" } }, [
                el("div", { class: "stat-label" }, T.corrText),
                el("div", { style: { fontWeight: "700", color: "var(--cd-forest)" } }, state.latestSpeech.corrected_text),
              ]),
            ]),
            (state.latestSpeech.corrections || []).length > 0
              ? el(
                  "div",
                  { style: { display: "flex", flexWrap: "wrap", gap: "6px" } },
                  state.latestSpeech.corrections.map((c) =>
                    el("span", { class: "diff-pill" }, [
                      el("span", { class: "diff-old" }, c.from),
                      el("span", {}, "→"),
                      el("span", { class: "diff-new" }, c.to),
                    ])
                  )
                )
              : null,
            (state.latestSpeech.layers_used || []).length > 0
              ? el("div", { style: { fontSize: "12.5px", color: "var(--cd-muted)" } }, [
                  el("strong", {}, `${T.layersLabel}: `),
                  state.latestSpeech.layers_used.map((l) => layerLabels[l] || l).join(" → "),
                  `  |  ${T.replyLangLabel}: ${T.langNames[state.latestSpeech.detected_language] || state.latestSpeech.detected_language}`,
                ])
              : null,
            ...(state.latestSpeech.ambiguous_items || []).map((amb) =>
              el("div", { class: "banner banner-warn", style: { flexDirection: "column" } }, [
                el("div", { style: { fontWeight: "700" } }, loc(amb, "question")),
                el(
                  "div",
                  { class: "chips" },
                  (amb.options || []).map((opt) =>
                    el(
                      "button",
                      {
                        class: "chip",
                        type: "button",
                        onClick: () =>
                          sendChat(
                            state.latestSpeech.original_text,
                            state.latestSpeech.corrected_text.replace(amb.original, opt)
                          ),
                      },
                      opt
                    )
                  )
                ),
              ])
            ),
          ])
        : null,

      state.chatMessages.length > 0
        ? el(
            "div",
            { class: "cd-card chat-list" },
            state.chatMessages.map((m) =>
              el("div", { class: `bubble ${m.role === "user" ? "bubble-user" : "bubble-bot"}` }, [
                el("div", {}, m.text),
                m.role === "assistant" ? buildVoicePlayer(m.text, m.lang) : null,
                m.quick?.length
                  ? el(
                      "div",
                      { class: "chips", style: { marginTop: "8px" } },
                      m.quick.map((q) =>
                        el("button", { class: "chip", type: "button", onClick: () => sendChat(q) }, q)
                      )
                    )
                  : null,
              ])
            )
          )
        : null,
    ]);
  }

  function renderHistory() {
    let obsTitle = "";
    let obsCrop = "";
    let obsDetails = "";

    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px" } }, [
      el("div", { class: "section-head", style: { marginBottom: "0" } }, [
        el("h1", { class: "page-title" }, T.historyTitle),
        el(
          "button",
          {
            class: `btn btn-sm ${state.compareMode ? "btn-primary" : "btn-soft"}`,
            type: "button",
            onClick: () => {
              state.compareMode = !state.compareMode;
              state.compareIds = [];
              state.compareData = null;
              render();
            },
          },
          `⚖️ ${T.compareBtn}`
        ),
      ]),

      el("div", { class: "cd-card", style: { display: "flex", gap: "8px" } }, [
        el("input", {
          class: "input",
          placeholder: T.searchPlaceholder,
          value: state.searchQuery,
          onInput: (e) => (state.searchQuery = e.target.value),
        }),
        el(
          "button",
          {
            class: "btn btn-primary",
            type: "button",
            onClick: async () => {
              await refreshRecords();
              render();
            },
          },
          "🔍"
        ),
      ]),

      state.compareMode && state.compareIds.length === 2
        ? el(
            "button",
            {
              class: "btn btn-primary btn-sm",
              type: "button",
              onClick: async () => {
                try {
                  state.compareData = await apiFetch(
                    `/api/reports/compare?a=${encodeURIComponent(state.compareIds[0])}&b=${encodeURIComponent(state.compareIds[1])}`
                  );
                  render();
                } catch (err) {
                  notify(err.message || "Unable to compare reports.", true);
                }
              },
            },
            T.compareSelected
          )
        : null,

      state.compareData
        ? el("div", { class: "grid-2" }, [
            el("div", { class: "cd-card" }, [
              el("h3", {}, loc(state.compareData.report_a, "disease_name")),
              el("p", { class: "page-sub" }, `${loc(state.compareData.report_a, "crop_name")} · ${state.compareData.report_a.affected_pct}%`),
              el("p", {}, `Severity: ${state.compareData.report_a.severity}`),
            ]),
            el("div", { class: "cd-card" }, [
              el("h3", {}, loc(state.compareData.report_b, "disease_name")),
              el("p", { class: "page-sub" }, `${loc(state.compareData.report_b, "crop_name")} · ${state.compareData.report_b.affected_pct}%`),
              el("p", {}, `Severity: ${state.compareData.report_b.severity}`),
            ]),
          ])
        : null,

      el("div", { class: "cd-card" }, [
        state.reports.length === 0
          ? el("div", { class: "empty-state" }, T.noReports)
          : el(
              "div",
              { style: { display: "flex", flexDirection: "column", gap: "10px" } },
              state.reports.map((r) => {
                const checked = state.compareIds.includes(r.id);
                return el("div", { class: "stat-box", style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px", flexWrap: "wrap" } }, [
                  el("div", { style: { display: "flex", alignItems: "center", gap: "10px" } }, [
                    state.compareMode
                      ? el("input", {
                          type: "checkbox",
                          checked,
                          onChange: () => {
                            if (checked) state.compareIds = state.compareIds.filter((i) => i !== r.id);
                            else if (state.compareIds.length < 2) state.compareIds.push(r.id);
                            render();
                          },
                        })
                      : null,
                    el("div", {}, [
                      el("strong", {}, loc(r, "disease_name")),
                      el("div", { style: { fontSize: "12px", color: "var(--cd-muted)" } }, `${loc(r, "crop_name")} · ${r.created_at || ""}`),
                    ]),
                  ]),
                  el("div", { style: { display: "flex", gap: "6px" } }, [
                    el("button", { class: "btn btn-soft btn-sm", type: "button", onClick: () => { state.modalReport = r; render(); } }, T.openReport),
                    el(
                      "button",
                      {
                        class: "btn btn-danger btn-sm",
                        type: "button",
                        onClick: async () => {
                          try {
                            await apiFetch(`/api/reports/${r.id}`, { method: "DELETE" });
                            await refreshRecords();
                            notify("Report deleted.");
                          } catch (err) {
                            notify(err.message || "Unable to delete report.", true);
                          }
                        },
                      },
                      T.deleteBtn
                    ),
                  ]),
                ]);
              })
            ),
      ]),

      el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "12px" } }, [
        el("h2", { style: { fontSize: "16px" } }, `📅 ${T.timelineTitle}`),
        el("div", { class: "grid-3" }, [
          el("input", { class: "input", placeholder: T.cropLabel, onInput: (e) => (obsCrop = e.target.value) }),
          el("input", { class: "input", placeholder: T.obsTitlePlaceholder, onInput: (e) => (obsTitle = e.target.value) }),
          el("input", { class: "input", placeholder: T.obsDetailsPlaceholder, onInput: (e) => (obsDetails = e.target.value) }),
        ]),
        el(
          "button",
          {
            class: "btn btn-primary btn-sm",
            style: { alignSelf: "flex-start" },
            type: "button",
            onClick: async () => {
              if (!obsTitle.trim()) return;
              try {
                await apiFetch("/api/timeline", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    crop_name_en: obsCrop,
                    crop_name_te: obsCrop,
                    crop_name_hi: obsCrop,
                    title_en: obsTitle,
                    title_te: obsTitle,
                    title_hi: obsTitle,
                    details_te: obsDetails,
                  }),
                });
                await refreshRecords();
                notify("Observation added!");
              } catch (err) {
                notify(err.message || "Unable to save observation.", true);
              }
            },
          },
          `+ ${T.addObsTitle}`
        ),
        state.timeline.length === 0
          ? el("div", { class: "empty-state" }, T.noTimeline)
          : el(
              "div",
              { style: { display: "flex", flexDirection: "column", gap: "8px" } },
              state.timeline.slice(0, 15).map((ev) =>
                el("div", { class: "timeline-item" }, [
                  el("div", { style: { fontWeight: "700", fontSize: "13.5px" } }, loc(ev, "title")),
                  el("div", { style: { fontSize: "12px", color: "var(--cd-muted)" } }, `${loc(ev, "crop_name")} · ${ev.created_at || ""}`),
                  ev.details_te ? el("div", { style: { fontSize: "12.5px" } }, ev.details_te) : null,
                ])
              )
            ),
      ]),
    ]);
  }

  function renderWeather() {
    let cityText = "";
    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px" } }, [
      el("div", {}, [el("h1", { class: "page-title" }, T.weatherTitle), el("p", { class: "page-sub" }, T.weatherPrompt)]),

      el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "12px" } }, [
        el("div", { class: "grid-3" }, [
          el(
            "select",
            {
              class: "select",
              value: state.selectedDistrict,
              onChange: (e) => {
                state.selectedDistrict = e.target.value;
                localStorage.setItem("cd_district", state.selectedDistrict);
                if (state.selectedDistrict) fetchWeather({ district: state.selectedDistrict });
              },
            },
            [
              el("option", { value: "" }, T.selectDistrict),
              ...state.districts.map((d) => el("option", { value: d.id }, loc(d, "name"))),
            ]
          ),
          el("input", { class: "input", placeholder: T.cityPlaceholder, onInput: (e) => (cityText = e.target.value) }),
          el("div", { style: { display: "flex", gap: "8px" } }, [
            el("button", { class: "btn btn-primary", type: "button", onClick: () => { if (cityText.trim()) fetchWeather({ location: cityText.trim() }); } }, T.checkWeather),
            el("button", { class: "btn btn-soft", type: "button", onClick: requestGpsWeather }, "📍 GPS"),
          ]),
        ]),
        state.weatherError ? el("div", { class: "banner banner-error" }, [el("span", {}, "⚠️"), el("span", {}, state.weatherError)]) : null,
      ]),

      state.weatherLoading
        ? el("div", { class: "cd-card empty-state" }, "⏳ Loading live weather...")
        : state.weather
        ? el("div", { style: { display: "flex", flexDirection: "column", gap: "16px" } }, [
            el("div", { class: "cd-card" }, [
              el("div", { class: "section-head" }, [
                el("h2", {}, `${loc(state.weather, "district")} — ${loc(state.weather.current, "condition")}`),
                el("span", { class: "badge badge-soft" }, state.weather.source || "live"),
              ]),
              el("div", { class: "grid-4" }, [
                el("div", { class: "stat-box" }, [el("div", { class: "stat-label" }, T.temp), el("div", { class: "stat-val" }, `${state.weather.current.temp_c ?? "—"}°C`)]),
                el("div", { class: "stat-box" }, [el("div", { class: "stat-label" }, T.humidity), el("div", { class: "stat-val" }, `${state.weather.current.humidity ?? "—"}%`)]),
                el("div", { class: "stat-box" }, [el("div", { class: "stat-label" }, T.rain), el("div", { class: "stat-val" }, `${state.weather.current.rain_mm ?? 0} mm`)]),
                el("div", { class: "stat-box" }, [el("div", { class: "stat-label" }, T.wind), el("div", { class: "stat-val" }, `${state.weather.current.wind_kmh ?? "—"} km/h`)]),
              ]),
            ]),

            (state.weather.risk_alerts || []).length > 0
              ? el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "10px" } }, [
                  el("h2", { style: { fontSize: "16px" } }, `🛡️ ${T.riskAlerts}`),
                  ...state.weather.risk_alerts.map((a) =>
                    el("div", { class: `banner ${a.level === "high" ? "banner-error" : a.level === "moderate" ? "banner-warn" : "banner-info"}` }, [
                      el("span", {}, a.level === "high" ? "🚨" : a.level === "moderate" ? "⚠️" : "✅"),
                      el("div", {}, [el("strong", {}, loc(a, "title")), el("div", {}, loc(a, "body"))]),
                    ])
                  ),
                ])
              : null,

            (state.weather.forecast || []).length > 0
              ? el("div", { class: "cd-card" }, [
                  el("h2", { style: { fontSize: "16px", marginBottom: "10px" } }, `📅 ${T.forecast5}`),
                  el(
                    "div",
                    { class: "grid-5" },
                    state.weather.forecast.map((d) =>
                      el("div", { class: "day-card" }, [
                        el("div", { style: { fontWeight: "700" } }, d.date),
                        el("div", { style: { color: "var(--cd-muted)", margin: "4px 0" } }, loc(d, "condition")),
                        el("div", { style: { fontWeight: "800", color: "var(--cd-forest)" } }, `${d.temp_max ?? "—"}° / ${d.temp_min ?? "—"}°`),
                        el("div", {}, `💧 ${d.rain_mm ?? 0} mm`),
                      ])
                    )
                  ),
                ])
              : null,
          ])
        : null,
    ]);
  }

  function renderPrevention() {
    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px" } }, [
      el("h1", { class: "page-title" }, T.preventionTitle),
      el(
        "div",
        { class: "grid-2" },
        state.tips.map((tip) =>
          el("div", { class: "cd-card" }, [
            el("span", { class: "badge badge-soft", style: { marginBottom: "8px" } }, tip.category || "tip"),
            el("h3", { style: { marginBottom: "6px" } }, loc(tip, "title")),
            el("p", { style: { fontSize: "13.5px", color: "var(--cd-muted)" } }, loc(tip, "body")),
          ])
        )
      ),
    ]);
  }

  function renderReminders() {
    let rTitle = "";
    let rDate = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px" } }, [
      el("h1", { class: "page-title" }, T.remindersTitle),
      el("div", { class: "cd-card", style: { display: "flex", gap: "10px", flexWrap: "wrap" } }, [
        el("input", { class: "input", style: { flex: "2", minWidth: "200px" }, placeholder: T.remTitlePlaceholder, onInput: (e) => (rTitle = e.target.value) }),
        el("input", { class: "input", style: { flex: "1", minWidth: "150px" }, type: "date", value: rDate, onChange: (e) => (rDate = e.target.value) }),
        el(
          "button",
          {
            class: "btn btn-primary",
            type: "button",
            onClick: async () => {
              if (!rTitle.trim()) return;
              try {
                await apiFetch("/api/reminders", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ title_en: rTitle, title_te: rTitle, title_hi: rTitle, due_date: rDate }),
                });
                await refreshRecords();
                notify("Reminder added!");
              } catch (err) {
                notify(err.message || "Unable to add reminder.", true);
              }
            },
          },
          `+ ${T.saveBtn}`
        ),
      ]),
      el("div", { class: "cd-card" }, [
        state.reminders.length === 0
          ? el("div", { class: "empty-state" }, T.noReminders)
          : el(
              "div",
              { style: { display: "flex", flexDirection: "column", gap: "10px" } },
              state.reminders.map((rem) =>
                el("div", { class: "stat-box", style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px" } }, [
                  el("label", { style: { display: "flex", alignItems: "center", gap: "10px", cursor: "pointer" } }, [
                    el("input", {
                      type: "checkbox",
                      checked: rem.completed,
                      onChange: async () => {
                        try {
                          await apiFetch(`/api/reminders/${rem.id}`, {
                            method: "PATCH",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({ completed: !rem.completed }),
                          });
                          await refreshRecords();
                          render();
                        } catch (err) {
                          notify(err.message || "Unable to update reminder.", true);
                        }
                      },
                    }),
                    el("div", {}, [
                      el("div", { style: { fontWeight: "700", textDecoration: rem.completed ? "line-through" : "none" } }, loc(rem, "title")),
                      el("div", { style: { fontSize: "12px", color: "var(--cd-muted)" } }, rem.due_date || ""),
                    ]),
                  ]),
                  el(
                    "button",
                    {
                      class: "btn btn-danger btn-sm",
                      type: "button",
                      onClick: async () => {
                        try {
                          await apiFetch(`/api/reminders/${rem.id}`, { method: "DELETE" });
                          await refreshRecords();
                          render();
                        } catch (err) {
                          notify(err.message || "Unable to delete reminder.", true);
                        }
                      },
                    },
                    T.deleteBtn
                  ),
                ])
              )
            ),
      ]),
    ]);
  }

  function renderExpert() {
    let fname = state.farmerName || "";
    let phone = "";
    let crop = state.expertPrefill.crop || "";
    let question = state.expertPrefill.question || "";
    let urgency = "normal";

    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px" } }, [
      el("h1", { class: "page-title" }, T.expertTitle),
      el("div", { class: "banner banner-info" }, [
        el("span", {}, "📞"),
        el("div", {}, [el("strong", {}, T.helplineTitle), el("div", {}, T.helplineText)]),
      ]),
      el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "12px" } }, [
        el("div", { class: "grid-2" }, [
          el("div", { class: "field" }, [el("label", {}, T.farmerName), el("input", { class: "input", value: fname, onInput: (e) => (fname = e.target.value) })]),
          el("div", { class: "field" }, [el("label", {}, T.phone), el("input", { class: "input", value: phone, onInput: (e) => (phone = e.target.value) })]),
        ]),
        el("div", { class: "grid-2" }, [
          el("div", { class: "field" }, [el("label", {}, T.cropLabel), el("input", { class: "input", value: crop, onInput: (e) => (crop = e.target.value) })]),
          el("div", { class: "field" }, [
            el("label", {}, T.urgency),
            el("select", { class: "select", value: urgency, onChange: (e) => (urgency = e.target.value) }, [
              el("option", { value: "normal" }, "Normal"),
              el("option", { value: "high" }, "High"),
            ]),
          ]),
        ]),
        el("div", { class: "field" }, [el("label", {}, T.question), el("textarea", { class: "textarea", value: question, onInput: (e) => (question = e.target.value) })]),
        el(
          "button",
          {
            class: "btn btn-primary",
            style: { alignSelf: "flex-start" },
            type: "button",
            onClick: async () => {
              if (!fname.trim() || phone.trim().length < 6 || question.trim().length < 2) {
                notify("Please fill name, phone, and question.", true);
                return;
              }
              try {
                await apiFetch("/api/expert-consult", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    farmer_name: fname,
                    phone,
                    district: state.selectedDistrict,
                    crop_name: crop,
                    urgency,
                    question,
                    report_id: state.expertPrefill.reportId,
                  }),
                });
                state.expertPrefill = { crop: "", question: "", reportId: null };
                await refreshRecords();
                notify("Expert request submitted!");
              } catch (err) {
                notify(err.message || "Unable to submit request.", true);
              }
            },
          },
          T.submitRequest
        ),
      ]),
      state.expertRequests.length > 0
        ? el("div", { class: "cd-card" }, [
            el("h2", { style: { fontSize: "16px", marginBottom: "10px" } }, T.pastRequests),
            ...state.expertRequests.slice(0, 8).map((r) =>
              el("div", { class: "stat-box", style: { marginBottom: "8px" } }, [
                el("strong", {}, `${r.farmer_name} (${r.crop_name || "Crop"})`),
                el("div", { style: { fontSize: "12.5px", color: "var(--cd-muted)" } }, r.question),
                el("div", { style: { fontSize: "11px", color: "var(--cd-muted)" } }, r.created_at || ""),
              ])
            ),
          ])
        : null,
    ]);
  }

  function renderSettings() {
    return el("div", { style: { display: "flex", flexDirection: "column", gap: "18px", maxWidth: "760px" } }, [
      el("div", {}, [el("h1", { class: "page-title" }, T.settingsTitle), el("p", { class: "page-sub" }, T.settingsSub)]),
      el("div", { class: "cd-card", style: { display: "flex", flexDirection: "column", gap: "14px" } }, [
        el("div", { class: "field" }, [
          el("label", {}, T.farmerName),
          el("input", {
            class: "input",
            value: state.farmerName,
            onInput: (e) => {
              state.farmerName = e.target.value;
              localStorage.setItem("cd_farmer_name", state.farmerName);
            },
          }),
        ]),
        el("div", { class: "field" }, [
          el("label", {}, T.defaultDistrict),
          el(
            "select",
            {
              class: "select",
              value: state.selectedDistrict,
              onChange: (e) => {
                state.selectedDistrict = e.target.value;
                localStorage.setItem("cd_district", state.selectedDistrict);
                notify("Default district saved.");
              },
            },
            [
              el("option", { value: "" }, T.selectDistrict),
              ...state.districts.map((d) => el("option", { value: d.id }, loc(d, "name"))),
            ]
          ),
        ]),
        el("div", { class: "field" }, [
          el("label", {}, "3 Dedicated Language Pages"),
          el("div", { class: "chips" }, [
            el("a", { href: "index.html", class: `chip ${LANG === "en" ? "active" : ""}`, style: { textDecoration: "none" } }, "English (index.html)"),
            el("a", { href: "te.html", class: `chip ${LANG === "te" ? "active" : ""}`, style: { textDecoration: "none" } }, "తెలుగు (te.html)"),
            el("a", { href: "hi.html", class: `chip ${LANG === "hi" ? "active" : ""}`, style: { textDecoration: "none" } }, "हिन्दी (hi.html)"),
          ]),
        ]),
        el("div", { class: "stat-box" }, [
          el("div", { style: { fontWeight: "700", marginBottom: "4px" } }, T.backendStatus),
          el("div", { style: { fontSize: "13px" } }, state.health?.ai_configured ? T.modeGemini : T.modeLocal),
          el("div", { style: { fontSize: "12px", color: "var(--cd-muted)", marginTop: "4px" } }, T.geminiNote),
        ]),
      ]),
    ]);
  }

  // --- Shell Render ---
  function render() {
    const root = document.getElementById("app");
    if (!root) return;

    const views = {
      dashboard: renderDashboard,
      analyze: renderAnalyze,
      upload: renderAnalyze,
      voice: renderVoice,
      history: renderHistory,
      weather: renderWeather,
      prevention: renderPrevention,
      reminders: renderReminders,
      expert: renderExpert,
      settings: renderSettings,
    };

    const sidebar = el("aside", { class: `sidebar ${state.mobileMenu ? "open" : ""}` }, [
      el("div", { class: "sidebar-brand" }, [
        el("div", { class: "brand-logo" }, "🌱"),
        el("div", {}, [
          el("div", { class: "brand-title" }, T.brand),
          el("div", { class: "brand-sub" }, T.brandSub),
        ]),
      ]),
      el(
        "nav",
        { class: "sidebar-nav" },
        NAV_ITEMS.map((item) =>
          el(
            "button",
            {
              class: `nav-item ${state.tab === item.id ? "active" : ""}`,
              type: "button",
              onClick: () => setTab(item.id),
            },
            [el("span", { class: "nav-icon" }, item.icon), el("span", {}, T.nav[item.id])]
          )
        )
      ),
      el("div", { class: "sidebar-foot" }, T.disclaimer.slice(0, 75) + "…"),
    ]);

    const backdrop = el("div", {
      class: `sidebar-backdrop ${state.mobileMenu ? "open" : ""}`,
      onClick: () => {
        state.mobileMenu = false;
        render();
      },
    });

    const topbar = el("header", { class: "topbar" }, [
      el("div", { class: "topbar-left" }, [
        el("button", { class: "menu-btn", type: "button", onClick: () => { state.mobileMenu = !state.mobileMenu; render(); } }, "☰"),
        el("div", { class: "page-crumb" }, T.nav[state.tab] || T.brand),
      ]),
      el("div", { class: "topbar-right" }, [
        el("span", { class: `status-pill ${state.health?.ai_configured ? "" : "warn"}` }, state.health?.ai_configured ? T.modeGemini : T.modeLocal),
        el("nav", { class: "lang-switch", "aria-label": "Language Pages" }, [
          el("a", { href: "index.html", class: `lang-pill ${LANG === "en" ? "active" : ""}` }, "EN"),
          el("a", { href: "te.html", class: `lang-pill ${LANG === "te" ? "active" : ""}` }, "తెలుగు"),
          el("a", { href: "hi.html", class: `lang-pill ${LANG === "hi" ? "active" : ""}` }, "हिन्दी"),
        ]),
      ]),
    ]);

    const content = el("main", { class: "content" }, [(views[state.tab] || renderDashboard)()]);

    const modal = state.modalReport
      ? el(
          "div",
          {
            class: "modal-backdrop",
            onClick: (e) => {
              if (e.target === e.currentTarget) {
                state.modalReport = null;
                render();
              }
            },
          },
          [
            el("div", { class: "modal-panel" }, [
              el("div", { class: "section-head" }, [
                el("h2", {}, T.openReport),
                el("button", { class: "btn btn-ghost btn-sm", type: "button", onClick: () => { state.modalReport = null; render(); } }, `✕ ${T.closeBtn}`),
              ]),
              buildReportCard(state.modalReport),
            ]),
          ]
        )
      : null;

    const toast = state.toast
      ? el("div", { class: `toast ${state.toast.isError ? "error" : ""}` }, state.toast.msg)
      : null;

    root.replaceChildren(
      el("div", { class: "shell" }, [sidebar, backdrop, el("div", { class: "main-wrap" }, [topbar, content])]),
      ...(modal ? [modal] : []),
      ...(toast ? [toast] : [])
    );
  }

  render();
  loadInitial();
})();
