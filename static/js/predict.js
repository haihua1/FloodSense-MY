function initPredictPage() {
    const SELECTED_LOCATION_KEY = "floodsense_selected_supported_location";
    const beginnerForm = document.getElementById("beginner-forecast-form");
    const livePanel = document.getElementById("prediction-live-panel");
    const resultBox = document.getElementById("prediction-result");
    const contextBox = document.getElementById("prediction-context");
    const confidenceValue = document.getElementById("confidence-value");
    const outputMetricLabel = document.getElementById("output-metric-label");
    const riskStatusValue = document.getElementById("risk-status-value");
    const riskHero = document.getElementById("risk-hero");
    const riskPercent = document.getElementById("risk-percent");
    const riskLevelBadge = document.getElementById("risk-level-badge");
    const riskProgressFill = document.getElementById("risk-progress-fill");
    const riskRecommendation = document.getElementById("risk-recommendation");
    const riskFactors = document.getElementById("risk-factors");
    const whyResultPanel = document.getElementById("why-result-panel");
    const locationData = JSON.parse(document.getElementById("location-data").textContent);
    const locationDetectionConfig = JSON.parse(document.getElementById("location-detection-config").textContent);
    const beginnerDateLimits = JSON.parse(document.getElementById("beginner-date-limits").textContent);
    const beginnerForecastDate = document.getElementById("beginner_forecast_date");
    const beginnerForecastHelp = document.getElementById("beginner-forecast-help");
    const beginnerLocationSelect = document.getElementById("beginner_location_name");
    const detectLocationButton = document.getElementById("detect-location-btn");
    const locationDetectionStatus = document.getElementById("location-detection-status");
    const locationDetectionSuggestion = document.getElementById("location-detection-suggestion");
    const subscriptionForm = document.getElementById("subscription-form");
    const subscriptionLocation = document.getElementById("subscription-location");
    const subscriptionStatus = document.getElementById("subscription-status");
    const subscriptionManagement = document.getElementById("subscription-management");
    const subscriptionManagementNote = document.getElementById("subscription-management-note");
    const reactivateButton = document.getElementById("reactivate-button");
    const subscriptionModal = document.getElementById("subscription-modal");
    const openSubscriptionModalButton = document.getElementById("open-subscription-modal");
    const closeSubscriptionModalButton = document.getElementById("close-subscription-modal");
    const subscriptionModalBackdrop = document.getElementById("subscription-modal-backdrop");
    const beginnerButton = document.getElementById("run-beginner-forecast");

    const plotLayout = {
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        font: { color: "#e8f1fb" },
        margin: { t: 24, r: 16, b: 10, l: 16 },
    };

    const RISK_COPY = {
        low: {
            title: "Low predicted flood risk",
            recommendation:
                "Conditions look manageable. Stay aware of local weather updates, but normal travel and outdoor plans are usually fine.",
        },
        moderate: {
            title: "Elevated predicted flood risk",
            recommendation:
                "Rain or catchment conditions may elevate risk. Monitor JPS / Infobanjir alerts, avoid low-lying roads if rain intensifies, and allow extra travel time.",
        },
        high: {
            title: "Elevated predicted flood risk",
            recommendation:
                "Elevated chance of flooding. Avoid flood-prone routes and underground car parks, delay non-essential travel if heavy rain is falling, and follow official emergency guidance.",
        },
        idle: {
            title: "Awaiting run",
            recommendation: "",
        },
    };

    function validateCoordinates(latitude, longitude) {
        const latitudeValue = Number(latitude);
        const longitudeValue = Number(longitude);
        if (!Number.isFinite(latitudeValue) || !Number.isFinite(longitudeValue)) {
            throw new Error("Location coordinates are unavailable.");
        }
        if (latitudeValue < -90 || latitudeValue > 90 || longitudeValue < -180 || longitudeValue > 180) {
            throw new Error("Location coordinates are invalid.");
        }
        return { latitude: latitudeValue, longitude: longitudeValue };
    }

    function calculateDistanceKm(latitude1, longitude1, latitude2, longitude2) {
        const first = validateCoordinates(latitude1, longitude1);
        const second = validateCoordinates(latitude2, longitude2);
        const earthRadiusKm = 6371.0088;
        const toRadians = (value) => (value * Math.PI) / 180;
        const latitudeDelta = toRadians(second.latitude - first.latitude);
        const longitudeDelta = toRadians(second.longitude - first.longitude);
        const haversine = Math.sin(latitudeDelta / 2) ** 2
            + Math.cos(toRadians(first.latitude)) * Math.cos(toRadians(second.latitude))
            * Math.sin(longitudeDelta / 2) ** 2;
        return earthRadiusKm * 2 * Math.asin(Math.sqrt(haversine));
    }

    function findNearestSupportedLocation(latitude, longitude) {
        const userCoordinates = validateCoordinates(latitude, longitude);
        const entries = Object.entries(locationData);
        if (!entries.length) throw new Error("No supported locations are configured.");
        const nearest = entries.reduce((best, [locationName, coordinates]) => {
            const distanceKm = calculateDistanceKm(userCoordinates.latitude, userCoordinates.longitude, coordinates.lat, coordinates.lng);
            return !best || distanceKm < best.distanceKm ? { locationName, distanceKm } : best;
        }, null);
        return {
            ...nearest,
            displayLatitude: userCoordinates.latitude.toFixed(3),
            displayLongitude: userCoordinates.longitude.toFixed(3),
            outsideCoverageArea: nearest.distanceKm > Number(locationDetectionConfig.outside_coverage_warning_km),
        };
    }

    function setSelectedLocation(locationName) {
        if (!Object.hasOwn(locationData, locationName)) return;
        beginnerLocationSelect.value = locationName;
        subscriptionLocation.value = locationName;
        try {
            sessionStorage.setItem(SELECTED_LOCATION_KEY, locationName);
        } catch {}
    }

    function useSavedOrDetectedLocation() {
        let savedLocation = null;
        try {
            savedLocation = sessionStorage.getItem(SELECTED_LOCATION_KEY);
        } catch {}
        if (savedLocation && Object.hasOwn(locationData, savedLocation)) {
            setSelectedLocation(savedLocation);
            locationDetectionStatus.textContent = `Using your nearest supported location from this browser session: ${savedLocation}.`;
            return;
        }
        detectLocation();
    }

    function setSubscriptionStatus(message, tone = "muted") {
        subscriptionStatus.textContent = message;
        subscriptionStatus.className = tone === "success"
            ? "text-sm text-emerald-300"
            : tone === "error"
              ? "text-sm text-rose-300"
              : "text-sm text-slate-400";
    }

    function openSubscriptionModal() {
        subscriptionModal.classList.remove("hidden");
        subscriptionModal.classList.add("flex");
        document.body.style.overflow = "hidden";
        window.setTimeout(() => document.getElementById("subscription-email").focus(), 0);
    }

    function closeSubscriptionModal() {
        subscriptionModal.classList.add("hidden");
        subscriptionModal.classList.remove("flex");
        document.body.style.overflow = "";
        openSubscriptionModalButton.focus();
    }

    function renderSubscriptionManagement(subscription) {
        subscriptionForm.classList.add("hidden");
        subscriptionManagement.classList.remove("hidden");
        subscriptionManagement.querySelector("h3").textContent = subscription.is_active ? "Subscription active" : "Subscription paused";
        subscriptionManagementNote.textContent = `${subscription.location} · Daily at ${subscription.preferred_time}`;
        reactivateButton.classList.toggle("hidden", subscription.is_active);
        document.getElementById("unsubscribe-button").classList.toggle("hidden", !subscription.is_active);
    }

    async function subscriptionRequest(url, options = {}) {
        const response = await fetch(url, {
            headers: { "Content-Type": "application/json", ...(options.headers || {}) },
            ...options,
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(parseApiError(data, "Subscriptions are temporarily unavailable. Predictions are not affected."));
        return data;
    }

    async function loadSubscriptionManagement() {
        try {
            const data = await subscriptionRequest("/api/subscriptions/manage");
            renderSubscriptionManagement(data.subscription);
        } catch (error) {
            // No management cookie is normal for users who did not subscribe.
            subscriptionForm.classList.remove("hidden");
            subscriptionManagement.classList.add("hidden");
        }
    }

    async function submitSubscription(event) {
        event.preventDefault();
        const formData = new FormData(subscriptionForm);
        setSubscriptionStatus("Saving optional subscription…");
        try {
            const data = await subscriptionRequest("/api/subscriptions", {
                method: "POST",
                body: JSON.stringify({
                    email: formData.get("email"),
                    location: formData.get("location"),
                    preferred_time: formData.get("preferred_time"),
                    consent_given: formData.get("consent_given") === "on",
                }),
            });
            setSubscriptionStatus(data.message, "success");
            renderSubscriptionManagement(data.subscription);
        } catch (error) {
            setSubscriptionStatus(error.message, "error");
        }
    }

    async function unsubscribeManagedSubscription() {
        try {
            const data = await subscriptionRequest("/api/subscriptions/manage", { method: "DELETE" });
            setSubscriptionStatus(data.message, "success");
            renderSubscriptionManagement(data.subscription);
        } catch (error) {
            setSubscriptionStatus(error.message, "error");
        }
    }

    async function reactivateManagedSubscription() {
        try {
            const data = await subscriptionRequest("/api/subscriptions/manage/reactivate", {
                method: "POST", body: JSON.stringify({ consent_given: true }),
            });
            setSubscriptionStatus(data.message, "success");
            renderSubscriptionManagement(data.subscription);
        } catch (error) {
            setSubscriptionStatus(error.message, "error");
        }
    }

    function showLocationDetectionFallback() {
        locationDetectionSuggestion.classList.add("hidden");
        locationDetectionSuggestion.innerHTML = "";
        locationDetectionStatus.textContent = "Location access was not provided. Please select a supported location manually.";
    }

    function showLocationSuggestion(suggestion) {
        const coverageMessage = suggestion.outsideCoverageArea
            ? " Your detected location is outside the main coverage area of this prototype. The prediction will use the nearest supported dataset location and may be less representative of your actual area."
            : " The prediction uses the nearest supported dataset location, not your exact coordinates.";
        setSelectedLocation(suggestion.locationName);
        locationDetectionStatus.textContent = `Nearest supported location selected: ${suggestion.locationName}. Detected area: ${suggestion.displayLatitude}, ${suggestion.displayLongitude} (rounded).`;
        locationDetectionSuggestion.classList.remove("hidden");
        locationDetectionSuggestion.innerHTML = `
            <p class="m-0 text-sm leading-relaxed text-slate-300"><strong>${suggestion.locationName}</strong> is approximately ${suggestion.distanceKm.toFixed(1)} km away and is now selected.${coverageMessage} You can still select another supported location manually.</p>
        `;
    }

    function detectLocation() {
        if (!navigator.geolocation) {
            showLocationDetectionFallback();
            return;
        }
        detectLocationButton.disabled = true;
        locationDetectionStatus.textContent = "Requesting optional location permission…";
        navigator.geolocation.getCurrentPosition(
            (position) => {
                let temporaryCoordinates = null;
                try {
                    temporaryCoordinates = validateCoordinates(position.coords?.latitude, position.coords?.longitude);
                    showLocationSuggestion(findNearestSupportedLocation(temporaryCoordinates.latitude, temporaryCoordinates.longitude));
                } catch (error) {
                    showLocationDetectionFallback();
                } finally {
                    temporaryCoordinates = null;
                    detectLocationButton.disabled = false;
                }
            },
            () => {
                showLocationDetectionFallback();
                detectLocationButton.disabled = false;
            },
            { enableHighAccuracy: false, maximumAge: 0, timeout: 10000 },
        );
    }

    function parseApiError(data, fallback = "Request failed.") {
        if (!data || data.detail == null) return fallback;
        if (typeof data.detail === "string") return data.detail;
        if (Array.isArray(data.detail)) {
            return data.detail.map((item) => item.msg || JSON.stringify(item)).join(" ");
        }
        return fallback;
    }

    function humanizeError(message) {
        const text = String(message || "");
        if (text.includes("end_date") && text.includes("out of allowed range")) {
            return "The selected forecast date is outside Open-Meteo's available range. Choose a date within the next 15 days.";
        }
        if (text.includes("15-day horizon")) {
            return text;
        }
        if (text.includes("Weather data unavailable from Open-Meteo")) {
            return text.replace("Weather data unavailable from Open-Meteo: ", "Open-Meteo could not provide data: ");
        }
        if (text.includes("could not reach Open-Meteo")) {
            return text;
        }
        if (text.includes("Model not trained")) {
            return "The flood model is not available yet. Train the model (script 04) and restart the app, or try Intermediate mode after training.";
        }
        return text;
    }

    function normalizeRiskLevel(level, probability) {
        const raw = String(level || "").toLowerCase();
        if (raw === "high" || raw === "moderate" || raw === "low") return raw;
        const p = Number(probability) || 0;
        if (p >= 60) return "high";
        if (p >= 30) return "moderate";
        return "low";
    }

    function riskBarColor(level) {
        if (level === "high") return "#ef4444";
        if (level === "moderate") return "#f59e0b";
        return "#22c55e";
    }

    function showGaugeUnavailable(message) {
        if (typeof Plotly !== "undefined" && Plotly.purge) {
            Plotly.purge("gauge-chart");
        }
        document.getElementById("gauge-chart").innerHTML = `
            <div class="risk-gauge-empty">
                <i class="bi bi-speedometer2" aria-hidden="true"></i>
                <span>${message}</span>
            </div>
        `;
    }

    function clearGauge() {
        if (typeof Plotly !== "undefined" && Plotly.purge) {
            Plotly.purge("gauge-chart");
        }
        document.getElementById("gauge-chart").innerHTML = "";
    }

    function showChartUnavailable(elementId, message) {
        const element = document.getElementById(elementId);
        if (element && typeof Plotly !== "undefined" && Plotly.purge) {
            Plotly.purge(element);
        }
        if (element) {
            element.classList.add("chart-box--empty");
            element.replaceChildren();
            element.innerHTML = `<div class="chart-empty-state"><i class="bi bi-bar-chart" aria-hidden="true"></i><span>${message}</span></div>`;
        }
    }

    function prepareChart(elementId) {
        const element = document.getElementById(elementId);
        if (!element) return;
        if (typeof Plotly !== "undefined" && Plotly.purge) {
            Plotly.purge(element);
        }
        element.replaceChildren();
        element.classList.remove("chart-box--empty");
    }

    function formatPredictionDate(value) {
        if (!value) return "Not available";
        const parsed = new Date(value);
        return Number.isNaN(parsed.getTime()) ? "Not available" : parsed.toLocaleDateString("en-MY", { timeZone: "Asia/Kuala_Lumpur" });
    }

    function setRiskHeroIdle(message) {
        riskHero.className = "risk-hero risk-hero--idle";
        riskPercent.textContent = "—";
        riskLevelBadge.className = "risk-level-badge risk-level-badge--idle";
        riskLevelBadge.textContent = "Awaiting run";
        riskProgressFill.style.width = "0%";
        riskProgressFill.style.background = "rgba(148, 163, 184, 0.35)";
        resultBox.textContent = message;
        confidenceValue.textContent = "—";
        outputMetricLabel.textContent = "Status";
        riskStatusValue.textContent = "Ready";
        riskRecommendation.classList.add("d-none");
        riskRecommendation.innerHTML = "";
        riskFactors.classList.add("d-none");
        riskFactors.innerHTML = "";
        whyResultPanel.innerHTML = `<p class="text-sm text-slate-400 md:col-span-3">${message}</p>`;
        showGaugeUnavailable("Run a prediction to see the flood risk gauge.");
        showChartUnavailable("rainfall-profile-chart", "Select a forecast date and run a prediction to view rainfall evidence.");
        showChartUnavailable("probability-profile-chart", "No hourly prediction profile is available yet.");
    }

    function renderGauge(probability, level) {
        const color = riskBarColor(level);
        Plotly.newPlot(
            "gauge-chart",
            [
                {
                    type: "indicator",
                    mode: "gauge+number",
                    value: Number(probability) || 0,
                    number: { suffix: "%", font: { size: 28, color: "#f8fafc" } },
                    title: { text: "Flood risk", font: { size: 13, color: "#94a3b8" } },
                    gauge: {
                        axis: { range: [0, 100], tickwidth: 1, tickcolor: "#64748b" },
                        bar: { color, thickness: 0.75 },
                        bgcolor: "rgba(15, 23, 42, 0.6)",
                        borderwidth: 1,
                        bordercolor: "rgba(148, 163, 184, 0.25)",
                        steps: [
                            { range: [0, 30], color: "rgba(34, 197, 94, 0.15)" },
                            { range: [30, 60], color: "rgba(245, 158, 11, 0.15)" },
                            { range: [60, 100], color: "rgba(239, 68, 68, 0.18)" },
                        ],
                        threshold: {
                            line: { color: "#e2e8f0", width: 2 },
                            thickness: 0.75,
                            value: Number(probability) || 0,
                        },
                    },
                },
            ],
            plotLayout,
            { responsive: true, displayModeBar: false },
        );
    }

    function buildRiskFactors(snapshot = {}) {
        const candidates = [
            { key: "rain_24h", label: "Rain last 24h", unit: "mm", weight: Number(snapshot.rain_24h) || 0 },
            { key: "rain_6h", label: "Rain last 6h", unit: "mm", weight: Number(snapshot.rain_6h) || 0 },
            { key: "rain_3h", label: "Rain last 3h", unit: "mm", weight: Number(snapshot.rain_3h) || 0 },
            { key: "precipitation", label: "Peak hourly rain", unit: "mm", weight: Number(snapshot.precipitation) || 0 },
            { key: "relative_humidity_2m", label: "Humidity", unit: "%", weight: (Number(snapshot.relative_humidity_2m) || 0) / 4 },
            { key: "cloud_cover", label: "Cloud cover", unit: "%", weight: (Number(snapshot.cloud_cover) || 0) / 5 },
        ];

        return candidates
            .filter((item) => snapshot[item.key] != null)
            .sort((a, b) => b.weight - a.weight)
            .slice(0, 3)
            .map((item) => ({
                label: item.label,
                value: `${snapshot[item.key]}${item.unit === "%" ? "%" : ` ${item.unit}`}`,
            }));
    }

    function renderWhyResult(data) {
        const indicators = data.explanation_indicators || [];
        if (!indicators.length) {
            whyResultPanel.innerHTML = `<p class="text-sm text-slate-400 md:col-span-3">No past-weather comparison is available for these readings.</p>`;
            return;
        }
        whyResultPanel.innerHTML = indicators.map((indicator) => `
            <article class="rounded-xl border border-white/10 bg-slate-950/40 p-4">
                <p class="text-xs font-mono uppercase tracking-wider text-cyan-300">${indicator.label}</p>
                <p class="mt-2 text-xl font-semibold text-slate-100">${indicator.value} ${indicator.unit}</p>
                <p class="mt-2 text-sm leading-relaxed text-slate-400">${indicator.relative_level}.</p>
            </article>
        `).join("");
    }

    function renderHourlyProfiles(data) {
        const rows = data.hourly_profile || [];
        if (!rows.length) {
            showChartUnavailable("rainfall-profile-chart", "Hourly data are available only for forecast-date predictions.");
            showChartUnavailable("probability-profile-chart", "Hourly data are available only for forecast-date predictions.");
            return;
        }
        const timestamps = rows.map((row) => row.timestamp);
        prepareChart("rainfall-profile-chart");
        prepareChart("probability-profile-chart");
        Plotly.newPlot("rainfall-profile-chart", [
            { type: "bar", name: "Hourly precipitation (mm)", x: timestamps, y: rows.map((row) => row.precipitation), marker: { color: "#38bdf8" } },
            { type: "scatter", mode: "lines", name: "Rain, 24h (mm)", x: timestamps, y: rows.map((row) => row.rain_24h), line: { color: "#f59e0b", width: 3 } },
            { type: "scatter", mode: "lines", name: "Rain, 6h (mm)", x: timestamps, y: rows.map((row) => row.rain_6h), line: { color: "#a78bfa", width: 2 } },
        ], {
            ...plotLayout,
            height: 390,
            margin: { t: 32, r: 28, b: 118, l: 66 },
            barmode: "overlay",
            xaxis: {
                title: { text: "Time (Malaysia time)", standoff: 18 },
                tickformat: "%H:%M",
                nticks: 6,
                showgrid: false,
            },
            yaxis: { title: { text: "Rainfall (mm)", standoff: 14 } },
            legend: { orientation: "h", x: 0, y: -0.38, xanchor: "left", yanchor: "top" },
        }, { responsive: true, displayModeBar: false });
        Plotly.newPlot("probability-profile-chart", [{
            type: "scatter", mode: "lines+markers", name: "Estimated flood risk", x: timestamps,
            y: rows.map((row) => row.probability), line: { color: "#fb7185", width: 3 }, marker: { size: 6 },
        }], {
            ...plotLayout,
            height: 390,
            margin: { t: 32, r: 28, b: 88, l: 76 },
            xaxis: {
                title: { text: "Time (Malaysia time)", standoff: 18 },
                tickformat: "%H:%M",
                nticks: 6,
                showgrid: false,
            },
            yaxis: { title: { text: "Estimated risk (%)", standoff: 14 }, range: [0, 100] },
        }, { responsive: true, displayModeBar: false });
    }

    function applyRiskHero(data, { modeLabel = "Model" } = {}) {
        const probability = Number(data.probability) || 0;
        const level = normalizeRiskLevel(data.risk_level, probability);
        const copy = RISK_COPY[level] || RISK_COPY.low;
        const rounded = probability.toFixed(probability % 1 === 0 ? 0 : 1);

        riskHero.className = `risk-hero risk-hero--${level}`;
        riskPercent.textContent = `${rounded}%`;
        riskLevelBadge.className = `risk-level-badge risk-level-badge--${level}`;
        riskLevelBadge.textContent = level.charAt(0).toUpperCase() + level.slice(1);
        riskProgressFill.style.width = `${Math.max(0, Math.min(100, probability))}%`;
        riskProgressFill.style.background = riskBarColor(level);

        resultBox.textContent = data.plain_language_explanation || `${copy.title} for ${data.location}.`;
        confidenceValue.textContent = `${probability.toFixed(1)}%`;
        document.querySelector("#confidence-value").previousElementSibling.textContent = "Estimated risk";
        outputMetricLabel.textContent = "Forecast date";
        riskStatusValue.textContent = `${data.location || "—"} · ${formatPredictionDate(data.target_date || data.peak_hour || data.prediction_timestamp)}`;

        riskRecommendation.classList.remove("d-none");
        riskRecommendation.innerHTML = `
            <span class="risk-recommendation__label">Recommendation</span>
            <p class="risk-recommendation__text">${copy.recommendation}</p>
        `;

        const factors = buildRiskFactors(data.weather_snapshot || data);
        if (factors.length) {
            riskFactors.classList.remove("d-none");
            riskFactors.innerHTML = `
                <span class="risk-factors__label">Key weather readings</span>
                <div class="risk-factors__grid">
                    ${factors
                        .map(
                            (factor) => `
                        <div class="risk-factor-chip">
                            <span>${factor.label}</span>
                            <strong>${factor.value}</strong>
                        </div>
                    `,
                        )
                        .join("")}
                </div>
            `;
        } else {
            riskFactors.classList.add("d-none");
            riskFactors.innerHTML = "";
        }

        renderGauge(probability, level);
        renderWhyResult(data);
        renderHourlyProfiles(data);
    }

    function showPredictionError(message, { modeLabel = "request", hint = "" } = {}) {
        clearLoadingState();
        const friendly = humanizeError(message);
        setRiskHeroIdle(`Unable to complete ${modeLabel}.`);
        riskHero.className = "risk-hero risk-hero--error";
        riskLevelBadge.className = "risk-level-badge risk-level-badge--error";
        riskLevelBadge.textContent = "Error";
        riskStatusValue.textContent = "Failed";
        resultBox.innerHTML = `<strong>Unable to complete ${modeLabel}</strong><br>${friendly}`;
        showGaugeUnavailable("No risk score to display.");
        renderContext(
            hint ||
                `<div class="muted-block">Try a different date within the next 15 days, or switch modes and run again.</div>`,
        );
    }

    function renderContext(html = "") {
        contextBox.innerHTML = html;
    }

    function setLoadingState(modeLabel, detail, { weatherOnly = false } = {}) {
        livePanel.classList.remove("d-none");
        const pills = weatherOnly
            ? `<span class="live-status-pill">Open-Meteo API</span><span class="live-status-pill">Running Model</span>`
            : `<span class="live-status-pill">Building Features</span><span class="live-status-pill">Running Model</span>`;
        livePanel.innerHTML = `
            <div class="live-status-grid">
                <div class="live-status-main">
                    <div class="scanner-ring"><div class="scanner-core"></div></div>
                    <div>
                        <span class="live-status-kicker">Live Prediction</span>
                        <h4>${modeLabel}</h4>
                        <p>${detail}</p>
                    </div>
                </div>
                <div class="live-status-pills">${pills}</div>
            </div>
        `;
        riskHero.className = "risk-hero risk-hero--loading";
        riskPercent.textContent = "…";
        riskLevelBadge.className = "risk-level-badge risk-level-badge--idle";
        riskLevelBadge.textContent = "Calculating";
        riskProgressFill.style.width = "15%";
        riskProgressFill.style.background = "rgba(34, 211, 238, 0.55)";
        resultBox.textContent = "Estimating flood risk…";
        confidenceValue.textContent = "—";
        outputMetricLabel.textContent = "Status";
        riskStatusValue.textContent = "Running";
        riskRecommendation.classList.add("d-none");
        riskFactors.classList.add("d-none");
        renderContext("");
        clearGauge();
    }

    function clearLoadingState() {
        livePanel.classList.add("d-none");
        livePanel.innerHTML = "";
    }

    function renderWeatherSection(data, { modeBadge = "FORECAST" } = {}) {
        const snap = data.weather_snapshot || {};
        const peakRain = data.precipitation ?? snap.precipitation ?? "—";
        const humidity = data.relative_humidity_2m ?? snap.relative_humidity_2m ?? "—";
        const wind = data.wind_speed_10m ?? snap.wind_speed_10m ?? "—";
        const pressure = data.pressure_msl ?? snap.pressure_msl ?? "—";
        const clouds = data.cloud_cover ?? snap.cloud_cover ?? "—";
        const temp =
            data.day_max_temperature ?? data.temperature_2m ?? snap.temperature_2m ?? "—";
        const dayRain = data.day_total_precipitation;
        const rain24 = snap.rain_24h;
        const rainBadge =
            dayRain != null ? `${dayRain} mm / day` : rain24 != null ? `${rain24} mm / 24h` : `${peakRain} mm peak`;

        return `
            <div class="weather-result">
                <div class="summary-topline">
                    <span class="summary-badge">${modeBadge}</span>
                    ${data.target_date ? `<span class="summary-badge">${data.target_date}</span>` : ""}
                    <span class="summary-badge">${data.location}</span>
                </div>
                <article class="weather-card">
                    <div class="weather-card-head">
                        <div>
                            <h4>Supporting weather</h4>
                            <p>${data.target_date || data.peak_hour ? `Forecast date: ${formatPredictionDate(data.target_date || data.peak_hour)}` : "Based on submitted conditions"}</p>
                        </div>
                        <span class="weather-badge">${rainBadge}</span>
                    </div>
                    <div class="weather-metrics">
                        <div><span>Peak Rain (1h)</span><strong>${peakRain} mm</strong></div>
                        <div><span>Temperature</span><strong>${temp}&deg;C</strong></div>
                        <div><span>Humidity</span><strong>${humidity}%</strong></div>
                        <div><span>Wind</span><strong>${wind} km/h</strong></div>
                        <div><span>Pressure</span><strong>${pressure} hPa</strong></div>
                        <div><span>Cloud Cover</span><strong>${clouds}%</strong></div>
                    </div>
                </article>
            </div>
        `;
    }

    function applyBeginnerRiskResult(data) {
        clearLoadingState();
        applyRiskHero(data, { modeLabel: "Beginner" });
        renderContext(renderWeatherSection(data, { modeBadge: "BEGINNER · OPEN-METEO + MODEL" }));
    }

    function syncBeginnerForecastDateLimits() {
        beginnerForecastDate.min = beginnerDateLimits.forecast_min;
        beginnerForecastDate.max = beginnerDateLimits.forecast_max;
        if (
            beginnerForecastDate.value < beginnerDateLimits.forecast_min ||
            beginnerForecastDate.value > beginnerDateLimits.forecast_max
        ) {
            beginnerForecastDate.value = beginnerDateLimits.forecast_min;
        }
        beginnerForecastHelp.textContent = `Pick a date from ${beginnerDateLimits.forecast_min} to ${beginnerDateLimits.forecast_max}. We load Open-Meteo forecast weather and score flood risk with the trained model.`;
    }

    function resetBeginnerOutput() {
        setRiskHeroIdle("Choose a date and location, then estimate flood risk to see the result here.");
        renderContext("");
    }

    async function runBeginnerForecast() {
        const payload = Object.fromEntries(new FormData(beginnerForm).entries());
        // Run full flood model on Open-Meteo forecast hours for the selected day
        const requestBody = {
            location_name: payload.location_name,
            target_date: payload.target_date,
            prediction_mode: "forecast",
        };

        setLoadingState(
            "Beginner Flood Risk",
            `Loading forecast weather for ${payload.location_name} on ${payload.target_date} and scoring flood probability.`,
            { weatherOnly: true },
        );

        try {
            const response = await fetch("/api/predict-beginner", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(requestBody),
            });

            const data = await response.json();
            if (!response.ok) {
                throw new Error(parseApiError(data, "Flood risk estimate failed."));
            }

            applyBeginnerRiskResult(data);
        } catch (error) {
            showPredictionError(error.message, {
                modeLabel: "beginner flood estimate",
                hint: `<div class="muted-block">Could not score flood risk for the selected location and date. Pick a date within the next 15 days, ensure the model is trained, and try again.</div>`,
            });
        }
    }

    beginnerLocationSelect.addEventListener("change", () => setSelectedLocation(beginnerLocationSelect.value));
    detectLocationButton.addEventListener("click", detectLocation);
    subscriptionForm.addEventListener("submit", submitSubscription);
    document.getElementById("unsubscribe-button").addEventListener("click", unsubscribeManagedSubscription);
    reactivateButton.addEventListener("click", reactivateManagedSubscription);
    openSubscriptionModalButton.addEventListener("click", openSubscriptionModal);
    closeSubscriptionModalButton.addEventListener("click", closeSubscriptionModal);
    subscriptionModalBackdrop.addEventListener("click", closeSubscriptionModal);
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !subscriptionModal.classList.contains("hidden")) closeSubscriptionModal();
    });
    if (new URLSearchParams(window.location.search).get("subscribe") === "1") openSubscriptionModal();

    syncBeginnerForecastDateLimits();
    resetBeginnerOutput();
    loadSubscriptionManagement();
    useSavedOrDetectedLocation();
    beginnerButton.addEventListener("click", runBeginnerForecast);
}

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initPredictPage);
} else {
    initPredictPage();
}
