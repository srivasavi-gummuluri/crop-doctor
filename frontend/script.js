const API_URL = "http://127.0.0.1:8000";

const appI18n = window.CropDoctorI18n;
const pageLang = appI18n.getPageLang();
const strings = appI18n.getStrings(pageLang);

// ==========================================
// GET HTML ELEMENTS
// ==========================================

const cropInput = document.getElementById("crop");
const cropAgeInput = document.getElementById("cropAge");
const problemInput = document.getElementById("problem");
const languageInput = document.getElementById("language");

const imageInput = document.getElementById("cropImage");
const imagePreview = document.getElementById("imagePreview");

const submitButton = document.getElementById("submitButton");
const result = document.getElementById("result");
const layersInfo = document.getElementById("layersInfo");

const historyButton = document.getElementById("historyButton");
const historyResult = document.getElementById("historyResult");

const weatherButton = document.getElementById("weatherButton");
const locationInput = document.getElementById("location");
const weatherResult = document.getElementById("weatherResult");

let uploadedImageName = "";
let currentPreviewUrl = null;


// ==========================================
// RESTORE DRAFT & 3-PAGE SWITCHER
// ==========================================

appI18n.restoreDraft();

if (languageInput) {
    languageInput.value = pageLang;
    languageInput.addEventListener("change", function () {
        appI18n.navigateToLanguagePage(languageInput.value);
    });
}

document.querySelectorAll(".lang-tab").forEach(function (link) {
    link.addEventListener("click", function () {
        appI18n.saveDraft();
    });
});


// ==========================================
// QUICK SYMPTOM CHIPS
// ==========================================

document.querySelectorAll(".chip").forEach(function (chip) {
    chip.addEventListener("click", function () {
        const text = chip.dataset.text || "";
        if (problemInput && text) {
            problemInput.value = text;
            window.lastInputWasVoice = false;
            problemInput.focus();
        }
    });
});


// ==========================================
// HELPER: READ API RESPONSE
// ==========================================

async function getResponseData(response) {
    const text = await response.text();

    try {
        return text ? JSON.parse(text) : {};
    } catch {
        throw new Error("Server returned an invalid response.");
    }
}

function formatApiError(data, fallback) {
    if (!data || !data.detail) return fallback;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
        return data.detail
            .map(function (item) {
                return item.msg || JSON.stringify(item);
            })
            .join("; ");
    }
    return fallback;
}


// ==========================================
// IMAGE PREVIEW (FIXED FOR <img> ELEMENT)
// ==========================================

if (imageInput && imagePreview) {
    imageInput.addEventListener("change", function () {
        const file = imageInput.files[0];

        uploadedImageName = "";

        if (currentPreviewUrl) {
            URL.revokeObjectURL(currentPreviewUrl);
            currentPreviewUrl = null;
        }

        if (!file) {
            imagePreview.removeAttribute("src");
            imagePreview.hidden = true;
            return;
        }

        const allowedTypes = ["image/jpeg", "image/png", "image/webp"];
        if (!allowedTypes.includes(file.type)) {
            alert(strings.invalidImage);
            imageInput.value = "";
            imagePreview.removeAttribute("src");
            imagePreview.hidden = true;
            return;
        }

        if (file.size > 5 * 1024 * 1024) {
            alert(strings.imageTooLarge);
            imageInput.value = "";
            imagePreview.removeAttribute("src");
            imagePreview.hidden = true;
            return;
        }

        currentPreviewUrl = URL.createObjectURL(file);
        imagePreview.src = currentPreviewUrl;
        imagePreview.hidden = false;
    });
}


// ==========================================
// UPLOAD CROP IMAGE
// ==========================================

async function uploadCropImage(file) {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(`${API_URL}/upload-image`, {
        method: "POST",
        body: formData,
    });

    const data = await getResponseData(response);

    if (!response.ok) {
        throw new Error(formatApiError(data, "Image upload failed."));
    }

    uploadedImageName = data.filename || "";
    return data;
}


// ==========================================
// RENDER 4-LAYER ANALYSIS DETAILS
// ==========================================

function renderLayersInfo(data) {
    if (!layersInfo) return;

    const layersUsed = Array.isArray(data.layers_used) ? data.layers_used : [];
    const replyLang = data.response_language || pageLang;

    if (!layersUsed.length) {
        layersInfo.hidden = true;
        layersInfo.replaceChildren();
        return;
    }

    layersInfo.replaceChildren();

    const heading = document.createElement("strong");
    heading.textContent = strings.layersHeading;
    layersInfo.appendChild(heading);

    const langLine = document.createElement("p");
    langLine.textContent =
        strings.replyLangLabel +
        ": " +
        appI18n.getLanguageDisplayName(replyLang, pageLang);
    layersInfo.appendChild(langLine);

    const layerLabels = layersUsed.map(function (key) {
        return strings.layerNames[key] || key;
    });

    const layersLine = document.createElement("p");
    layersLine.textContent =
        strings.layersUsedLabel + ": " + layerLabels.join(" → ");
    layersInfo.appendChild(layersLine);

    layersInfo.hidden = false;
}


// ==========================================
// CROP ANALYSIS
// ==========================================

async function analyzeCrop(event) {
    if (event) {
        event.preventDefault();
    }

    if (!cropInput || !cropAgeInput || !problemInput || !languageInput || !result) {
        console.error("Some crop analysis HTML elements are missing.");
        return;
    }

    const crop = cropInput.value.trim();
    const cropAge = cropAgeInput.value.trim();
    const message = problemInput.value.trim();
    const language = languageInput.value || pageLang;

    if (!crop || !cropAge || !message) {
        alert(strings.missingFields);
        return;
    }

    const numericAge = Number(cropAge);
    if (!Number.isInteger(numericAge) || numericAge <= 0 || numericAge > 3650) {
        alert(strings.invalidAge);
        return;
    }

    if (submitButton) {
        submitButton.disabled = true;
        submitButton.textContent = strings.analyzingBtn;
    }

    result.textContent = strings.analyzingStatus;
    if (layersInfo) {
        layersInfo.hidden = true;
    }

    try {
        if (imageInput && imageInput.files.length > 0 && !uploadedImageName) {
            await uploadCropImage(imageInput.files[0]);
        }

        const response = await fetch(`${API_URL}/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                crop: crop,
                crop_age: numericAge,
                message: message,
                language: language,
                image_filename: uploadedImageName || null,
            }),
        });

        const data = await getResponseData(response);

        if (!response.ok) {
            throw new Error(formatApiError(data, "Crop analysis failed."));
        }

        const responseLang = data.response_language || language;
        window.lastResponseLanguage = responseLang;

        if (data.reply) {
            result.textContent = data.reply;
        } else if (data.message) {
            result.textContent = data.message;
        } else {
            result.textContent = strings.noReport;
        }

        renderLayersInfo(data);

        // If the farmer spoke the problem, automatically read the reply back
        // in the exact same language they used.
        if (window.lastInputWasVoice && data.reply && typeof window.speakCropResponse === "function") {
            window.speakCropResponse(data.reply, responseLang);
        }

        await loadQueryHistory();
    } catch (error) {
        console.error("Crop analysis error:", error);
        result.textContent = strings.analyzeError + error.message;
    } finally {
        if (submitButton) {
            submitButton.disabled = false;
            submitButton.textContent = strings.analyzeBtn;
        }
    }
}

if (submitButton) {
    const cropForm = submitButton.closest("form");
    if (cropForm) {
        cropForm.addEventListener("submit", analyzeCrop);
    } else {
        submitButton.addEventListener("click", analyzeCrop);
    }
}


// ==========================================
// FARMER QUERY HISTORY
// ==========================================

async function loadQueryHistory() {
    if (!historyResult) return;

    historyResult.textContent = strings.historyLoading;

    try {
        const response = await fetch(`${API_URL}/queries`);
        const data = await getResponseData(response);

        if (!response.ok) {
            throw new Error(formatApiError(data, "Unable to load query history."));
        }

        historyResult.replaceChildren();

        if (!Array.isArray(data) || data.length === 0) {
            historyResult.textContent = strings.historyEmpty;
            return;
        }

        data.forEach(function (item) {
            const card = document.createElement("div");
            card.className = "history-card";

            const heading = document.createElement("h3");
            heading.textContent = "🌾 " + item.crop;

            const age = document.createElement("p");
            age.textContent =
                strings.historyAge + ": " + item.crop_age + " " + strings.historyDays;

            const message = document.createElement("p");
            message.textContent = strings.historyProblem + ": " + item.message;

            const langCode = item.response_language || item.language || "en";
            const language = document.createElement("p");
            language.textContent =
                strings.historyLang + ": " + appI18n.getLanguageDisplayName(langCode, pageLang);

            card.append(heading, age, message, language);

            if (item.detected_symptom) {
                const symptom = document.createElement("p");
                const symptomLabel =
                    strings.symptoms[item.detected_symptom] || item.detected_symptom;
                symptom.textContent = strings.historySymptom + ": " + symptomLabel;
                card.appendChild(symptom);
            }

            if (item.image_filename) {
                const imgTag = document.createElement("p");
                imgTag.textContent = "📷 " + strings.historyImage;
                card.appendChild(imgTag);
            }

            historyResult.appendChild(card);
        });
    } catch (error) {
        console.error("History error:", error);
        historyResult.textContent = strings.historyError + error.message;
    }
}

if (historyButton) {
    historyButton.addEventListener("click", function (event) {
        event.preventDefault();
        loadQueryHistory();
    });
}


// ==========================================
// WEATHER INFORMATION + FARMER ADVISORY
// ==========================================

if (weatherButton && locationInput && weatherResult) {
    weatherButton.addEventListener("click", async function (event) {
        event.preventDefault();

        const location = locationInput.value.trim();
        if (!location) {
            alert(strings.enterLocation);
            return;
        }

        weatherButton.disabled = true;
        weatherResult.textContent = strings.weatherLoading;

        try {
            const response = await fetch(
                `${API_URL}/weather?location=${encodeURIComponent(location)}`
            );
            const data = await getResponseData(response);

            if (!response.ok) {
                throw new Error(formatApiError(data, "Weather information unavailable."));
            }

            weatherResult.replaceChildren();

            function addWeatherLine(label, value, unit = "") {
                const paragraph = document.createElement("p");
                paragraph.textContent =
                    label +
                    ": " +
                    (value ?? strings.weatherNotAvailable) +
                    (unit ? " " + unit : "");
                weatherResult.appendChild(paragraph);
            }

            const heading = document.createElement("h3");
            heading.textContent = strings.weatherHeading + data.location;
            weatherResult.appendChild(heading);

            if (data.state) {
                addWeatherLine(strings.weatherState, data.state);
            }

            addWeatherLine(
                strings.weatherTemp,
                data.temperature,
                data.temperature_unit || "°C"
            );
            addWeatherLine(
                strings.weatherHumidity,
                data.humidity,
                data.humidity_unit || "%"
            );
            addWeatherLine(
                strings.weatherPrecip,
                data.precipitation,
                data.precipitation_unit || "mm"
            );
            addWeatherLine(
                strings.weatherWind,
                data.wind_speed,
                data.wind_speed_unit || "km/h"
            );

            if (data.weather_time) {
                addWeatherLine(strings.weatherTime, data.weather_time);
            }

            if (Array.isArray(data.advisory_flags) && data.advisory_flags.length > 0) {
                const adviceBox = document.createElement("div");
                adviceBox.className = "weather-advice";

                const adviceTitle = document.createElement("strong");
                adviceTitle.textContent = strings.weatherAdviceTitle;
                adviceBox.appendChild(adviceTitle);

                data.advisory_flags.forEach(function (flag) {
                    const tipText = strings.advisories[flag];
                    if (tipText) {
                        const tipLine = document.createElement("p");
                        tipLine.textContent = "• " + tipText;
                        adviceBox.appendChild(tipLine);
                    }
                });

                weatherResult.appendChild(adviceBox);
            }
        } catch (error) {
            console.error("Weather error:", error);
            weatherResult.textContent = strings.weatherError + error.message;
        } finally {
            weatherButton.disabled = false;
        }
    });
}

console.log(`🌱 Crop Doctor initialized (page language: ${pageLang}).`);
