// Shared localization & 3-page switcher helpers for Crop Doctor (EN / TE / HI)

const PAGE_FILES = {
    en: "index.html",
    te: "te.html",
    hi: "hi.html",
};

const DRAFT_STORAGE_KEY = "cropDoctorDraft";

const SPEECH_LOCALES = {
    en: "en-IN",
    te: "te-IN",
    hi: "hi-IN",
};

const LANGUAGE_NAMES = {
    en: { en: "English", te: "ఇంగ్లీష్", hi: "अंग्रेज़ी" },
    te: { en: "Telugu", te: "తెలుగు", hi: "तेलुगु" },
    hi: { en: "Hindi", te: "हिन्दी", hi: "हिन्दी" },
};

const UI_TEXT = {
    en: {
        analyzeBtn: "Analyze Crop Problem",
        analyzingBtn: "Analyzing...",
        analyzingStatus: "🌱 Analyzing your crop problem...",
        noReport: "Analysis completed, but no report was returned.",
        missingFields: "Please enter crop name, crop age, and crop problem.",
        invalidAge: "Please enter a valid crop age in days (1–3650).",
        invalidImage: "Please select a valid JPG, PNG, or WEBP image.",
        imageTooLarge: "Image must be smaller than 5 MB.",
        analyzeError: "Unable to analyze crop: ",
        historyLoading: "Loading query history...",
        historyEmpty: "No previous queries found.",
        historyError: "Unable to load history: ",
        historyAge: "Crop Age",
        historyDays: "days",
        historyProblem: "Problem",
        historyLang: "Language",
        historySymptom: "Symptom",
        historyImage: "Image attached",
        enterLocation: "Please enter your village or city name.",
        weatherLoading: "🌦️ Fetching local weather...",
        weatherHeading: "🌦️ Weather in ",
        weatherState: "State",
        weatherTemp: "🌡️ Temperature",
        weatherHumidity: "💧 Humidity",
        weatherPrecip: "🌧️ Precipitation",
        weatherWind: "💨 Wind Speed",
        weatherTime: "Weather Time",
        weatherNotAvailable: "Not available",
        weatherError: "Unable to get weather: ",
        weatherAdviceTitle: "🌾 Weather Farming Tips",
        advisories: {
            high_humidity: "High humidity (≥80%): Watch closely for fungal spots or white patches.",
            high_temperature: "High temperature (≥35°C): Check soil moisture to prevent leaf drying.",
            rain: "Rain detected: Delay spraying so chemicals are not washed off.",
            high_wind: "Strong wind (≥20 km/h): Avoid spraying to prevent drift.",
        },
        layersHeading: "🔎 4-Layer Analysis Summary",
        replyLangLabel: "Reply Language",
        layersUsedLabel: "Layers Used",
        layerNames: {
            dictionary: "1. Dictionary",
            phonetic_normalization: "2. Phonetic Normalization",
            fuzzy_matching: "3. Fuzzy Matching",
            context_correction: "4. Context Correction",
        },
        voiceListening: "Listening... Please speak now.",
        voiceCaptured: "Speech captured: ",
        voiceError: "Voice recognition error: ",
        voiceUnsupported: "Speech recognition is not supported in this browser.",
        voiceAlertUnsupported: "Please use Chrome or Edge for voice recognition.",
        ttsEmpty: "No response available to read.",
        ttsUnsupported: "Text-to-speech is not supported in this browser.",
        symptoms: {
            brown_spots: "Brown spots",
            yellow_leaves: "Yellow leaves",
            dry_leaves: "Dry leaves",
            leaf_fall: "Leaf fall",
            white_patches: "White patches",
            insect_problem: "Insect problem",
        },
    },
    te: {
        analyzeBtn: "పంట సమస్యను విశ్లేషించండి",
        analyzingBtn: "విశ్లేషిస్తోంది...",
        analyzingStatus: "🌱 మీ పంట సమస్యను విశ్లేషిస్తోంది...",
        noReport: "విశ్లేషణ పూర్తయింది, కానీ నివేదిక అందలేదు.",
        missingFields: "దయచేసి పంట పేరు, పంట వయస్సు మరియు సమస్యను నమోదు చేయండి.",
        invalidAge: "దయచేసి సరైన పంట వయస్సు (1–3650 రోజులు) నమోదు చేయండి.",
        invalidImage: "దయచేసి సరైన JPG, PNG లేదా WEBP ఫోటోను ఎంచుకోండి.",
        imageTooLarge: "ఫోటో పరిమాణం 5 MB కంటే తక్కువగా ఉండాలి.",
        analyzeError: "పంట విశ్లేషణ సాధ్యం కాలేదు: ",
        historyLoading: "ప్రశ్నల చరిత్ర లోడ్ అవుతోంది...",
        historyEmpty: "గత ప్రశ్నలు ఏవీ లేవు.",
        historyError: "చరిత్ర లోడ్ చేయడం సాధ్యం కాలేదు: ",
        historyAge: "పంట వయస్సు",
        historyDays: "రోజులు",
        historyProblem: "సమస్య",
        historyLang: "భాష",
        historySymptom: "లక్షణం",
        historyImage: "ఫోటో జతచేయబడింది",
        enterLocation: "దయచేసి మీ గ్రామం లేదా నగరం పేరు నమోదు చేయండి.",
        weatherLoading: "🌦️ స్థానిక వాతావరణ సమాచారం తెస్తోంది...",
        weatherHeading: "🌦️ వాతావరణం: ",
        weatherState: "రాష్ట్రం",
        weatherTemp: "🌡️ ఉష్ణోగ్రత",
        weatherHumidity: "💧 తేమ",
        weatherPrecip: "🌧️ వర్షపాతం",
        weatherWind: "💨 గాలి వేగం",
        weatherTime: "వాతావరణ సమయం",
        weatherNotAvailable: "అందుబాటులో లేదు",
        weatherError: "వాతావరణం పొందలేకపోయాము: ",
        weatherAdviceTitle: "🌾 వాతావరణ వ్యవసాయ సూచనలు",
        advisories: {
            high_humidity: "అధిక తేమ (≥80%): ఫంగస్ మచ్చలు లేదా తెల్లని మచ్చల కోసం పంటను గమనించండి.",
            high_temperature: "అధిక ఉష్ణోగ్రత (≥35°C): ఆకులు ఎండిపోకుండా నేల తేమను సరిచూడండి.",
            rain: "వర్షం ఉంది: మందు కొట్టుకుపోకుండా స్ప్రే చేయడం వాయిదా వేయండి.",
            high_wind: "బలమైన గాలి (≥20 km/h): మందు చెల్లాచెదురు కాకుండా స్ప్రే చేయకండి.",
        },
        layersHeading: "🔎 4-లేయర్ విశ్లేషణ వివరాలు",
        replyLangLabel: "సమాధాన భాష",
        layersUsedLabel: "ఉపయోగించిన లేయర్లు",
        layerNames: {
            dictionary: "1. నిఘంటువు",
            phonetic_normalization: "2. ధ్వని సాధారణీకరణ",
            fuzzy_matching: "3. ఫజీ మ్యాచింగ్",
            context_correction: "4. సందర్భ సవరణ",
        },
        voiceListening: "వింటున్నాము... దయచేసి ఇప్పుడు మాట్లాడండి.",
        voiceCaptured: "మాట గ్రహించబడింది: ",
        voiceError: "వాయిస్ గుర్తింపు లోపం: ",
        voiceUnsupported: "ఈ బ్రౌజర్‌లో వాయిస్ గుర్తింపు అందుబాటులో లేదు.",
        voiceAlertUnsupported: "వాయిస్ గుర్తింపు కోసం దయచేసి Chrome లేదా Edge ఉపయోగించండి.",
        ttsEmpty: "వినడానికి సమాధానం అందుబాటులో లేదు.",
        ttsUnsupported: "ఈ బ్రౌజర్‌లో ఆడియో పఠనం అందుబాటులో లేదు.",
        symptoms: {
            brown_spots: "గోధుమ మచ్చలు",
            yellow_leaves: "పసుపు ఆకులు",
            dry_leaves: "ఆకులు ఎండిపోవడం",
            leaf_fall: "ఆకులు రాలడం",
            white_patches: "తెల్లని మచ్చలు",
            insect_problem: "పురుగుల సమస్య",
        },
    },
    hi: {
        analyzeBtn: "फसल समस्या का विश्लेषण करें",
        analyzingBtn: "विश्लेषण हो रहा है...",
        analyzingStatus: "🌱 आपकी फसल की समस्या का विश्लेषण हो रहा है...",
        noReport: "विश्लेषण पूरा हुआ, लेकिन कोई रिपोर्ट नहीं मिली।",
        missingFields: "कृपया फसल का नाम, फसल की उम्र और समस्या दर्ज करें।",
        invalidAge: "कृपया सही फसल उम्र (1–3650 दिन) दर्ज करें।",
        invalidImage: "कृपया सही JPG, PNG या WEBP फोटो चुनें।",
        imageTooLarge: "फोटो का आकार 5 MB से कम होना चाहिए।",
        analyzeError: "फसल विश्लेषण नहीं हो सका: ",
        historyLoading: "इतिहास लोड हो रहा है...",
        historyEmpty: "कोई पिछला प्रश्न नहीं मिला।",
        historyError: "इतिहास लोड नहीं हो सका: ",
        historyAge: "फसल की उम्र",
        historyDays: "दिन",
        historyProblem: "समस्या",
        historyLang: "भाषा",
        historySymptom: "लक्षण",
        historyImage: "फोटो संलग्न",
        enterLocation: "कृपया अपने गांव या शहर का नाम दर्ज करें।",
        weatherLoading: "🌦️ स्थानीय मौसम जानकारी ला रहे हैं...",
        weatherHeading: "🌦️ मौसम: ",
        weatherState: "राज्य",
        weatherTemp: "🌡️ तापमान",
        weatherHumidity: "💧 नमी",
        weatherPrecip: "🌧️ वर्षा",
        weatherWind: "💨 हवा की गति",
        weatherTime: "मौसम का समय",
        weatherNotAvailable: "उपलब्ध नहीं",
        weatherError: "मौसम जानकारी नहीं मिल सकी: ",
        weatherAdviceTitle: "🌾 मौसम आधारित कृषि सुझाव",
        advisories: {
            high_humidity: "अधिक नमी (≥80%): फफूंद वाले या सफेद दागों के लिए फसल की जांच करें।",
            high_temperature: "अधिक तापमान (≥35°C): पत्ते सूखने से बचाने के लिए मिट्टी की नमी जांचें।",
            rain: "बारिश के संकेत: दवा बहने से बचाने के लिए अभी छिड़काव टालें।",
            high_wind: "तेज़ हवा (≥20 km/h): दवा उड़ने से बचाने के लिए छिड़काव न करें।",
        },
        layersHeading: "🔎 4-लेयर विश्लेषण सारांश",
        replyLangLabel: "जवाब की भाषा",
        layersUsedLabel: "उपयोग की गई लेयर",
        layerNames: {
            dictionary: "1. शब्दकोश",
            phonetic_normalization: "2. ध्वनि सामान्यीकरण",
            fuzzy_matching: "3. फज़ी मिलान",
            context_correction: "4. संदर्भ सुधार",
        },
        voiceListening: "सुन रहे हैं... कृपया अब बोलें।",
        voiceCaptured: "आवाज़ सुनी गई: ",
        voiceError: "वॉइस पहचान त्रुटि: ",
        voiceUnsupported: "इस ब्राउज़र में वॉइस पहचान समर्थित नहीं है।",
        voiceAlertUnsupported: "वॉइस पहचान के लिए कृपया Chrome या Edge का उपयोग करें।",
        ttsEmpty: "सुनने के लिए कोई जवाब उपलब्ध नहीं है।",
        ttsUnsupported: "इस ब्राउज़र में आवाज़ में पढ़ना समर्थित नहीं है।",
        symptoms: {
            brown_spots: "भूरे दाग",
            yellow_leaves: "पीले पत्ते",
            dry_leaves: "सूखे पत्ते",
            leaf_fall: "पत्ते गिरना",
            white_patches: "सफेद दाग",
            insect_problem: "कीट समस्या",
        },
    },
};

function getPageLang() {
    const raw = document.body?.dataset?.pageLang || "en";
    return UI_TEXT[raw] ? raw : "en";
}

function getStrings(lang = getPageLang()) {
    return UI_TEXT[lang] || UI_TEXT.en;
}

function getLanguageDisplayName(langCode, uiLang = getPageLang()) {
    return LANGUAGE_NAMES[langCode]?.[uiLang] || langCode;
}

function saveDraft() {
    try {
        const draft = {
            location: document.getElementById("location")?.value || "",
            crop: document.getElementById("crop")?.value || "",
            cropAge: document.getElementById("cropAge")?.value || "",
            problem: document.getElementById("problem")?.value || "",
        };
        sessionStorage.setItem(DRAFT_STORAGE_KEY, JSON.stringify(draft));
    } catch {
        // Ignore storage restrictions
    }
}

function restoreDraft() {
    try {
        const raw = sessionStorage.getItem(DRAFT_STORAGE_KEY);
        if (!raw) return;
        const draft = JSON.parse(raw);

        const setIfEmpty = (id, value) => {
            const el = document.getElementById(id);
            if (el && !el.value && value) {
                el.value = value;
            }
        };

        setIfEmpty("location", draft.location);
        setIfEmpty("crop", draft.crop);
        setIfEmpty("cropAge", draft.cropAge);
        setIfEmpty("problem", draft.problem);
    } catch {
        // Ignore malformed draft
    }
}

function navigateToLanguagePage(targetLang) {
    const page = PAGE_FILES[targetLang];
    if (!page || targetLang === getPageLang()) return;
    saveDraft();
    window.location.href = page;
}

window.CropDoctorI18n = {
    PAGE_FILES,
    SPEECH_LOCALES,
    getPageLang,
    getStrings,
    getLanguageDisplayName,
    saveDraft,
    restoreDraft,
    navigateToLanguagePage,
};
