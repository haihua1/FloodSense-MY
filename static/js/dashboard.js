(function initDashboardPage() {
    const REFRESH_MS = 5 * 60 * 1000;
    const SELECTED_LOCATION_KEY = "floodsense_selected_supported_location";
    const SUBSCRIPTION_PROMPT_DISMISSED_KEY = "floodsense_subscription_prompt_dismissed";
    const LOCATION_COORDS = {
        Kajang: { lat: 2.9935, lng: 101.7874 },
        Klang: { lat: 3.0438, lng: 101.4453 },
        "Kuala Lumpur": { lat: 3.139, lng: 101.6869 },
        "Subang Jaya": { lat: 3.0567, lng: 101.5851 },
    };

    const elements = {
        livePill: document.getElementById("dashboard-live-pill"),
        cachePill: document.getElementById("dashboard-cache-pill"),
        updatedAt: document.getElementById("dashboard-updated-at"),
        refreshBtn: document.getElementById("dashboard-refresh-btn"),
        alert: document.getElementById("dashboard-alert"),
        navAlertStatus: document.getElementById("nav-alert-status"),
        navAlertText: document.getElementById("nav-alert-text"),
        navAlertPing: document.getElementById("nav-alert-ping"),
        navAlertDot: document.getElementById("nav-alert-dot"),
        kpiFloodWarnings: document.getElementById("kpi-flood-warnings"),
        kpiFloodSeverity: document.getElementById("kpi-flood-severity"),
        kpiFloodStations: document.getElementById("kpi-flood-stations"),
        kpiWeatherLocations: document.getElementById("kpi-weather-locations"),
        kpiWeatherSignals: document.getElementById("kpi-weather-signals"),
        weatherGrid: document.getElementById("weather-forecast-grid"),
        floodBody: document.getElementById("flood-stations-body"),
        floodMonitoringSummary: document.getElementById("flood-monitoring-summary"),
        nearestStationCard: document.getElementById("nearest-station-card"),
        feedHealth: document.getElementById("dashboard-feed-health"),
        subscriptionModal: document.getElementById("dashboard-subscription-modal"),
        subscriptionBackdrop: document.getElementById("dashboard-subscription-backdrop"),
        subscriptionClose: document.getElementById("dashboard-subscription-close"),
        subscriptionSkip: document.getElementById("dashboard-subscription-skip"),
        subscriptionForm: document.getElementById("dashboard-subscription-form"),
        subscriptionEmail: document.getElementById("dashboard-subscription-email"),
        subscriptionLocation: document.getElementById("dashboard-subscription-location"),
        subscriptionStatus: document.getElementById("dashboard-subscription-status"),
    };

    const PILL_LIVE = "inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-emerald-200";
    const PILL_WARN = "inline-flex items-center gap-2 rounded-full border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-amber-200";
    const PILL_NEUTRAL = "inline-flex items-center rounded-full border border-white/10 bg-white/5 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-slate-400";

    const SEVERITY_CHIP = {
        "severity-danger": "inline-flex items-center rounded-full border border-rose-500/30 bg-rose-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-rose-300",
        "severity-warning": "inline-flex items-center rounded-full border border-orange-500/30 bg-orange-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-orange-300",
        "severity-alert": "inline-flex items-center rounded-full border border-yellow-500/30 bg-yellow-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-yellow-300",
        "severity-error": "inline-flex items-center rounded-full border border-slate-500/30 bg-slate-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-slate-300",
        "severity-normal": "inline-flex items-center rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-emerald-300",
    };

    const RISK_CHIP = {
        "risk-high": "inline-flex w-fit items-center rounded-full border border-orange-500/35 bg-orange-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-orange-300",
        "risk-moderate": "inline-flex w-fit items-center rounded-full border border-yellow-500/35 bg-yellow-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-yellow-300",
        "risk-low": "inline-flex w-fit items-center rounded-full border border-emerald-500/35 bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-emerald-300",
    };

    const MARQUEE_CARD = {
        "risk-low": "relative flex w-[210px] shrink-0 flex-col gap-1.5 overflow-hidden rounded-xl border border-emerald-500/30 bg-gradient-to-br from-emerald-500/20 to-surface-900/90 p-4 shadow-lg",
        "risk-moderate": "relative flex w-[210px] shrink-0 flex-col gap-1.5 overflow-hidden rounded-xl border border-yellow-500/35 bg-gradient-to-br from-yellow-500/20 to-surface-900/90 p-4 shadow-lg",
        "risk-high": "relative flex w-[210px] shrink-0 flex-col gap-1.5 overflow-hidden rounded-xl border border-orange-500/40 bg-gradient-to-br from-orange-500/25 to-rose-950/40 p-4 shadow-lg shadow-orange-500/10",
        unavailable: "relative flex w-[210px] shrink-0 flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-white/15 bg-white/3 p-4 text-center",
    };

    let map = null;
    let markerLayer = null;
    let refreshTimer = null;
    let isLoading = false;
    let detectedSupportedLocation = null;
    let lastWeatherLocations = [];
    let lastFloodStations = [];

    function restoreSelectedLocation() {
        try {
            const savedLocation = sessionStorage.getItem(SELECTED_LOCATION_KEY);
            if (savedLocation && Object.hasOwn(LOCATION_COORDS, savedLocation)) {
                detectedSupportedLocation = savedLocation;
            }
        } catch {}
    }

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
        return Object.entries(LOCATION_COORDS).reduce((nearest, [locationName, coordinates]) => {
            const distanceKm = calculateDistanceKm(
                userCoordinates.latitude,
                userCoordinates.longitude,
                coordinates.lat,
                coordinates.lng,
            );
            return !nearest || distanceKm < nearest.distanceKm
                ? { locationName, distanceKm }
                : nearest;
        }, null);
    }

    function focusDetectedLocation() {
        if (!map || !detectedSupportedLocation) return;
        const coordinates = LOCATION_COORDS[detectedSupportedLocation];
        if (coordinates) {
            map.setView([coordinates.lat, coordinates.lng], 11);
        }
    }

    function rememberSelectedLocation(locationName) {
        try {
            sessionStorage.setItem(SELECTED_LOCATION_KEY, locationName);
        } catch {}
    }

    function syncSubscriptionLocation() {
        if (detectedSupportedLocation && elements.subscriptionLocation) {
            elements.subscriptionLocation.value = detectedSupportedLocation;
        }
    }

    function subscriptionPromptWasDismissed() {
        try {
            return sessionStorage.getItem(SUBSCRIPTION_PROMPT_DISMISSED_KEY) === "true";
        } catch {
            return false;
        }
    }

    function dismissSubscriptionPrompt() {
        elements.subscriptionModal.classList.add("hidden");
        elements.subscriptionModal.classList.remove("flex");
        try {
            sessionStorage.setItem(SUBSCRIPTION_PROMPT_DISMISSED_KEY, "true");
        } catch {}
    }

    function showSubscriptionPrompt() {
        if (subscriptionPromptWasDismissed()) return;
        syncSubscriptionLocation();
        elements.subscriptionModal.classList.remove("hidden");
        elements.subscriptionModal.classList.add("flex");
        window.setTimeout(() => elements.subscriptionEmail.focus(), 0);
    }

    function setSubscriptionStatus(message, tone = "muted") {
        elements.subscriptionStatus.textContent = message;
        elements.subscriptionStatus.className = tone === "success"
            ? "text-sm text-emerald-300"
            : tone === "error"
              ? "text-sm text-rose-300"
              : "text-sm text-slate-400";
    }

    async function submitDashboardSubscription(event) {
        event.preventDefault();
        const formData = new FormData(elements.subscriptionForm);
        setSubscriptionStatus("Saving optional subscription…");
        try {
            const response = await fetch("/api/subscriptions", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    email: formData.get("email"),
                    location: formData.get("location"),
                    preferred_time: formData.get("preferred_time"),
                    consent_given: formData.get("consent_given") === "on",
                }),
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) {
                throw new Error(typeof data.detail === "string" ? data.detail : "Subscriptions are temporarily unavailable. Dashboard monitoring is not affected.");
            }
            setSubscriptionStatus(data.message || "Your optional subscription is active.", "success");
            window.setTimeout(dismissSubscriptionPrompt, 1400);
        } catch (error) {
            setSubscriptionStatus(error.message, "error");
        }
    }

    function orderLocationsForDetectedArea(locations) {
        if (!detectedSupportedLocation) return locations || [];
        return [...(locations || [])].sort((first, second) => {
            const firstMatches = first.location_name === detectedSupportedLocation;
            const secondMatches = second.location_name === detectedSupportedLocation;
            return Number(secondMatches) - Number(firstMatches);
        });
    }

    function stationDistanceToDetectedArea(station) {
        if (!detectedSupportedLocation) return null;
        const supportedCoordinates = LOCATION_COORDS[detectedSupportedLocation];
        if (!supportedCoordinates || station.latitude == null || station.longitude == null) return null;
        try {
            return calculateDistanceKm(
                supportedCoordinates.lat,
                supportedCoordinates.lng,
                station.latitude,
                station.longitude,
            );
        } catch {
            return null;
        }
    }

    function orderStationsForDetectedArea(stations) {
        return (stations || [])
            .map((station) => ({ station, distanceKm: stationDistanceToDetectedArea(station) }))
            .sort((first, second) => {
                if (first.distanceKm == null && second.distanceKm == null) return 0;
                if (first.distanceKm == null) return 1;
                if (second.distanceKm == null) return -1;
                return first.distanceKm - second.distanceKm;
            });
    }

    function requestLocationOnDashboardLoad() {
        if (!navigator.geolocation) {
            setAlert("Location access is unavailable in this browser. Dashboard monitoring remains available.", "warning");
            return;
        }

        setAlert("Location access is optional. It is only used to identify the nearest supported location for this prototype.", "warning");
        navigator.geolocation.getCurrentPosition(
            (position) => {
                try {
                    const nearest = findNearestSupportedLocation(position.coords.latitude, position.coords.longitude);
                    if (!nearest) throw new Error("No supported locations are configured.");
                    detectedSupportedLocation = nearest.locationName;
                    rememberSelectedLocation(detectedSupportedLocation);
                    syncSubscriptionLocation();
                    focusDetectedLocation();
                    renderWeather(lastWeatherLocations);
                    renderFloodTable(lastFloodStations);
                    setAlert(
                        `Detected nearest supported location: ${nearest.locationName} (${nearest.distanceKm.toFixed(1)} km away). Exact device coordinates are not stored.`,
                        "warning",
                    );
                } catch (error) {
                    setAlert("Location could not be used. Dashboard monitoring remains available.", "warning");
                }
            },
            () => {
                setAlert("Location access was not provided. Dashboard monitoring remains available.", "warning");
            },
            { enableHighAccuracy: false, maximumAge: 0, timeout: 10000 },
        );
    }

    function severityClass(level) {
        const normalized = String(level || "UNKNOWN").toUpperCase();
        if (normalized === "DANGER") return "severity-danger";
        if (normalized === "WARNING") return "severity-warning";
        if (normalized === "ALERT") return "severity-alert";
        if (normalized === "ERROR") return "severity-error";
        return "severity-normal";
    }

    const STATUS_HELP = {
        NORMAL: "No immediate JPS station warning is reported.",
        ALERT: "The river level has increased significantly above Normal.",
        WARNING: "The river level is near flooding level.",
        DANGER: "JPS reports a serious flood condition at this station.",
    };

    const STATUS_ACTION = {
        NORMAL: "Routine monitoring continues. Keep checking official updates if conditions change.",
        ALERT: "Pay closer attention and monitor official updates.",
        WARNING: "Authorities may prepare evacuation actions. Follow official warnings closely.",
        DANGER: "Follow instructions and updates from Malaysian authorities immediately.",
    };

    const TREND_HELP = {
        RISING: { label: "↑ Rising", help: "Water level is increasing." },
        FALLING: { label: "↓ Falling", help: "Water level is decreasing." },
        RECEDING: { label: "↓ Falling", help: "Water level is decreasing." },
        NO_CHANGE: { label: "→ Stable", help: "Water level has little or no change." },
    };

    function statusDisplay(value) {
        const raw = String(value || "UNKNOWN").toUpperCase();
        return { raw, label: raw.charAt(0) + raw.slice(1).toLowerCase(), help: STATUS_HELP[raw] || "Status reported by JPS." };
    }

    function trendDisplay(value) {
        const raw = String(value || "UNKNOWN").toUpperCase();
        return TREND_HELP[raw] || { label: "— Unknown", help: "No trend is available from JPS." };
    }

    function riskClass(level) {
        if (level === "high") return "risk-high";
        if (level === "moderate") return "risk-moderate";
        return "risk-low";
    }

    const LOCATION_STYLES = {
        Kajang: { slug: "loc-kajang", icon: "bi-geo-alt-fill" },
        Klang: { slug: "loc-klang", icon: "bi-water" },
        "Kuala Lumpur": { slug: "loc-kuala-lumpur", icon: "bi-building" },
        "Subang Jaya": { slug: "loc-subang-jaya", icon: "bi-houses-fill" },
    };

    function locationSlug(name) {
        return LOCATION_STYLES[name]?.slug || "loc-kajang";
    }

    function locationIcon(name) {
        return LOCATION_STYLES[name]?.icon || "bi-geo-alt-fill";
    }

    function weatherIcon(risk) {
        if (risk === "high") return "bi-cloud-rain-heavy-fill";
        if (risk === "moderate") return "bi-cloud-drizzle-fill";
        return "bi-sun-fill";
    }

    function escapeHtml(value) {
        return String(value ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function formatNumber(value, suffix = "") {
        if (value === null || value === undefined || Number.isNaN(Number(value))) {
            return "—";
        }
        return `${Number(value).toFixed(value % 1 === 0 ? 0 : 2)}${suffix}`;
    }

    function formatTimestamp(iso) {
        if (!iso) return "—";
        const date = new Date(iso);
        if (Number.isNaN(date.getTime())) return iso;
        return date.toLocaleString("en-MY", { hour12: false });
    }

    function rainfallDisplay(station) {
        const value = formatNumber(station.rainfall_latest_1hr, " mm");
        return station.rainfall_category ? `${value} · ${escapeHtml(station.rainfall_category)}` : value;
    }

    function setAlert(message, tone = "warning") {
        if (!message) {
            elements.alert.classList.add("hidden");
            elements.alert.textContent = "";
            return;
        }
        const tones = {
            warning: "border-amber-500/30 bg-amber-500/10 text-amber-100",
            danger: "border-rose-500/30 bg-rose-500/10 text-rose-100",
        };
        elements.alert.className = `mt-4 rounded-xl border px-4 py-3 text-sm ${tones[tone] || tones.warning}`;
        elements.alert.textContent = message;
        elements.alert.classList.remove("hidden");
    }

    function updateNavAlert(summary, degraded = false) {
        if (!elements.navAlertStatus) return;

        const count = Number(summary.flood_active_warnings ?? 0);
        const severity = String(summary.flood_highest_severity || "NORMAL").toUpperCase();

        elements.navAlertStatus.classList.remove("hidden");
        elements.navAlertStatus.classList.add("md:flex");

        if (count > 0) {
            elements.navAlertStatus.className = "hidden items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition md:flex border-rose-500/35 bg-rose-950/50 text-rose-200";
            elements.navAlertPing?.classList.add("animate-ping");
            elements.navAlertDot?.classList.remove("bg-emerald-400");
            elements.navAlertDot?.classList.add("bg-rose-500");
            elements.navAlertText.textContent = `${count} active warning${count === 1 ? "" : "s"} · ${severity}`;
        } else if (degraded) {
            elements.navAlertStatus.className = "hidden items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition md:flex border-amber-500/30 bg-amber-950/35 text-amber-200";
            elements.navAlertPing?.classList.remove("animate-ping");
            elements.navAlertDot?.classList.remove("bg-emerald-400", "bg-rose-500");
            elements.navAlertDot?.classList.add("bg-amber-400");
            elements.navAlertText.textContent = "Cached official data";
        } else {
            elements.navAlertStatus.className = "hidden items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition md:flex border-emerald-500/25 bg-emerald-950/30 text-emerald-200";
            elements.navAlertPing?.classList.remove("animate-ping");
            elements.navAlertDot?.classList.remove("bg-rose-500");
            elements.navAlertDot?.classList.add("bg-emerald-400");
            elements.navAlertText.textContent = "All clear — Klang Valley";
        }
    }

    function updateStatusPills(payload) {
        const degraded = payload.degraded_mode;
        elements.livePill.textContent = "";
        elements.livePill.className = degraded ? PILL_WARN : PILL_LIVE;
        elements.livePill.innerHTML = `<span class="h-1.5 w-1.5 rounded-full ${degraded ? "bg-amber-400" : "bg-emerald-400"}"></span>${degraded ? "Degraded Mode" : "Live Monitoring"}`;

        const weatherCache = payload.weather?.cache_status || "unknown";
        const floodCache = payload.flood?.cache_status || "unknown";
        elements.cachePill.className = PILL_NEUTRAL;
        elements.cachePill.textContent = `Weather: ${weatherCache} | Flood: ${floodCache}`;
    }

    function renderSummary(summary, degraded = false) {
        elements.kpiFloodWarnings.textContent = summary.flood_active_warnings ?? "0";
        elements.kpiFloodSeverity.textContent = `Highest: ${summary.flood_highest_severity || "NORMAL"}`;
        elements.kpiFloodStations.textContent = summary.flood_stations_tracked ?? "0";
        elements.kpiWeatherLocations.textContent = `${summary.weather_locations_online ?? 0}/${summary.weather_locations_total ?? 4}`;
        elements.kpiWeatherSignals.textContent = summary.elevated_forecast_signals ?? "0";
        updateNavAlert(summary, degraded);
    }

    function buildMarqueeCard(location, day) {
        const risk = riskClass(day.risk_level);
        const name = location.location_name;
        const iconColor = risk === "risk-high" ? "text-orange-400" : risk === "risk-moderate" ? "text-yellow-300" : "text-emerald-300";

        return `
            <article class="weather-marquee-card ${risk} ${locationSlug(name)} ${MARQUEE_CARD[risk]} ${name === detectedSupportedLocation ? "ring-2 ring-cyan-300/80 shadow-glow" : ""}">
                <div class="weather-marquee-location relative z-10 flex items-center gap-2 font-display text-sm font-bold">
                    <i class="bi ${locationIcon(name)}"></i>
                    <span>${escapeHtml(name)}</span>
                </div>
                ${name === detectedSupportedLocation ? '<span class="relative z-10 w-fit rounded-full border border-cyan-300/35 bg-cyan-400/15 px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider text-cyan-100">Your nearest supported area</span>' : ""}
                <div class="relative z-10 font-mono text-[10px] uppercase tracking-wider text-slate-400">${escapeHtml(day.date)}</div>
                <div class="relative z-10 text-xl ${iconColor}">
                    <i class="bi ${weatherIcon(day.risk_level)}"></i>
                </div>
                <div class="relative z-10 font-display text-base font-bold text-slate-100">${formatNumber(day.min_temp)}° – ${formatNumber(day.max_temp)}°C</div>
                <div class="relative z-10 line-clamp-3 flex-grow text-xs leading-relaxed text-slate-400" title="${escapeHtml(day.summary_forecast || "")}">${escapeHtml(day.summary_forecast || "—")}</div>
                <div class="relative z-10 font-mono text-[10px] text-slate-500">${escapeHtml(day.summary_when || "")}</div>
                <span class="${RISK_CHIP[risk]}">${escapeHtml(day.risk_level)}</span>
            </article>
        `;
    }

    function renderWeather(locations) {
        if (!locations || locations.length === 0) {
            elements.weatherGrid.innerHTML = `<div class="px-4 py-6 text-center text-sm text-slate-500">No weather forecast data available.</div>`;
            return;
        }

        const cards = [];
        orderLocationsForDetectedArea(locations).forEach((location, locIndex) => {
            const days = location.days || [];
            if (!location.available || days.length === 0) {
                cards.push(`
                    <article class="weather-marquee-card unavailable ${MARQUEE_CARD.unavailable}">
                        <div class="weather-marquee-location flex items-center gap-2 font-display text-sm font-bold text-slate-300">
                            <i class="bi bi-exclamation-circle"></i>
                            <span>${escapeHtml(location.location_name)}</span>
                        </div>
                        <span class="text-xs text-slate-500">No upstream data</span>
                    </article>
                `);
                return;
            }

            days.forEach((day, dayIndex) => {
                if (dayIndex === 0 && locIndex > 0) {
                    cards.push(`<div class="mx-1 w-0.5 shrink-0 self-stretch rounded-full bg-gradient-to-b from-transparent via-cyan-500/30 to-transparent" aria-hidden="true"></div>`);
                }
                cards.push(buildMarqueeCard(location, day));
            });
        });

        if (cards.length === 0) {
            elements.weatherGrid.innerHTML = `<div class="px-4 py-6 text-center text-sm text-slate-500">No weather forecast data available.</div>`;
            return;
        }

        const trackContent = cards.join("");
        const useMarquee = cards.length > 3;

        elements.weatherGrid.innerHTML = `
            <div class="weather-marquee-track ${useMarquee ? "" : "is-static"}">
                ${trackContent}
                ${useMarquee ? trackContent : ""}
            </div>
        `;
    }

    function renderFloodTable(stations) {
        if (!stations || stations.length === 0) {
            elements.floodBody.innerHTML = `<tr><td colspan="6" class="px-4 py-8 text-center text-slate-500">No Klang Valley stations returned from JPS feed.</td></tr>`;
            elements.floodMonitoringSummary.textContent = "No Klang Valley monitoring stations are currently available.";
            elements.nearestStationCard.classList.add("hidden");
            return;
        }

        const orderedStations = orderStationsForDetectedArea(stations);
        renderFloodMonitoringOverview(orderedStations);
        elements.floodBody.innerHTML = orderedStations.map(({ station, distanceKm }, index) => {
            const sev = severityClass(station.water_level_indicator);
            const status = statusDisplay(station.water_level_indicator);
            const trend = trendDisplay(station.water_level_trend);
            const isNearestStation = detectedSupportedLocation && index === 0 && distanceKm != null;
            const locationNote = isNearestStation
                ? `<div class="mt-1 inline-flex items-center gap-1 rounded-full border border-cyan-300/30 bg-cyan-400/10 px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider text-cyan-100" title="This is the nearest supported monitoring station and may not represent conditions at your exact location."><i class="bi bi-geo-alt-fill"></i> Nearest to ${escapeHtml(detectedSupportedLocation)} · ${distanceKm.toFixed(1)} km</div>`
                : `<div class="text-xs text-slate-500">${escapeHtml(station.state || "—")}</div>`;
            return `
            <tr class="transition hover:bg-white/3 ${isNearestStation ? "bg-cyan-500/10 ring-1 ring-inset ring-cyan-400/25" : ""}">
                <td class="px-4 py-3">
                    <strong class="text-slate-200">${escapeHtml(station.station_name)}</strong>
                    ${locationNote}
                </td>
                <td class="px-4 py-3 text-slate-300">${escapeHtml(station.district || "—")}</td>
                <td class="px-4 py-3 font-mono text-slate-200" title="Current measured water level at this monitoring station.">${formatNumber(station.water_level_current, " m")}${thresholdGuide(station)}</td>
                <td class="px-4 py-3"><span class="${SEVERITY_CHIP[sev]}" title="${escapeHtml(status.help)}">${escapeHtml(status.label)}</span></td>
                <td class="px-4 py-3 text-slate-300" title="${escapeHtml(trend.help)} JPS does not provide the comparison interval in this feed.">${escapeHtml(trend.label)}</td>
                <td class="px-4 py-3 font-mono text-slate-300">${rainfallDisplay(station)}</td>
            </tr>
        `;
        }).join("");
    }

    function thresholdGuide(station, showUnavailable = false) {
        const levels = [
            ["Normal", station.water_level_normal_level],
            ["Alert", station.water_level_alert_level],
            ["Warning", station.water_level_warning_level],
            ["Danger", station.water_level_danger_level],
        ].filter(([, value]) => value != null && Number.isFinite(Number(value)));
        const ordered = levels.length === 4 && levels.every(([, value], index) => index === 0 || Number(value) >= Number(levels[index - 1][1]));
        if (!ordered) {
            return showUnavailable
                ? '<p class="mt-3 text-xs text-slate-500">A reliable station threshold sequence is unavailable from this feed, so no distance to the next level is calculated.</p>'
                : "";
        }
        return `<details class="mt-1 text-xs text-slate-500"><summary class="cursor-pointer">Water level guide</summary><div class="mt-1">${levels.map(([label, value]) => `${label}: ${formatNumber(value, " m")}`).join(" · ")}</div></details>`;
    }

    function renderFloodMonitoringOverview(orderedStations) {
        const stations = orderedStations.map(({ station }) => station);
        const statusCounts = Object.fromEntries(["NORMAL", "ALERT", "WARNING", "DANGER"].map((status) => [status, stations.filter((station) => String(station.water_level_indicator).toUpperCase() === status).length]));
        const rising = stations.filter((station) => String(station.water_level_trend).toUpperCase() === "RISING").length;
        const stable = stations.filter((station) => String(station.water_level_trend).toUpperCase() === "NO_CHANGE").length;
        const concerning = statusCounts.WARNING + statusCounts.DANGER;
        elements.floodMonitoringSummary.className = `mb-4 rounded-xl border p-4 text-sm ${concerning ? "border-rose-500/30 bg-rose-500/10 text-rose-100" : "border-emerald-500/25 bg-emerald-500/10 text-slate-300"}`;
        elements.floodMonitoringSummary.innerHTML = `
            <strong class="block text-slate-100">${concerning ? `⚠ ${concerning} station${concerning === 1 ? "" : "s"} at Warning or Danger level` : "No Warning or Danger stations in the available source data"}</strong>
            <span>${stations.length} stations · ${statusCounts.NORMAL} Normal · ${statusCounts.ALERT} Alert · ${statusCounts.WARNING} Warning · ${statusCounts.DANGER} Danger · ${rising} Rising · ${stable} Stable</span>`;

        if (!detectedSupportedLocation || orderedStations[0].distanceKm == null) {
            elements.nearestStationCard.classList.add("hidden");
            return;
        }
        const { station, distanceKm } = orderedStations[0];
        const status = statusDisplay(station.water_level_indicator);
        const trend = trendDisplay(station.water_level_trend);
        elements.nearestStationCard.classList.remove("hidden");
        elements.nearestStationCard.innerHTML = `
            <p class="font-mono text-[10px] uppercase tracking-wider text-cyan-300">Official Monitoring Status · JPS</p>
            <strong class="mt-1 block text-slate-100">${escapeHtml(station.station_name)}</strong>
            <p class="mt-1 text-xs text-slate-500" title="This is the nearest supported monitoring station and may not represent conditions at your exact location.">Nearest to ${escapeHtml(detectedSupportedLocation)} · ${distanceKm.toFixed(1)} km · may not represent your exact location</p>
            <div class="mt-3 grid gap-2 text-sm sm:grid-cols-2">
                <span>Water Level: <strong class="text-slate-100">${formatNumber(station.water_level_current, " m")}</strong></span>
                <span>Status: <strong class="text-slate-100">${escapeHtml(status.label)}</strong></span>
                <span>Trend: <strong class="text-slate-100">${escapeHtml(trend.label)}</strong></span>
                <span>1-Hour Rainfall: <strong class="text-slate-100">${rainfallDisplay(station)}</strong></span>
            </div>
            <div class="mt-3 rounded-lg border border-white/8 bg-slate-950/30 p-3 text-xs leading-relaxed text-slate-300">
                <strong class="block text-slate-100">What Happens Next?</strong>
                <span>${escapeHtml(status.help)} ${escapeHtml(STATUS_ACTION[status.raw] || "Follow official monitoring information.")}</span>
            </div>
            ${thresholdGuide(station, true)}`;
    }

    function initMap() {
        if (map) return;
        map = L.map("dashboard-map").setView([3.1, 101.6], 10);
        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "&copy; OpenStreetMap contributors",
        }).addTo(map);
        markerLayer = L.layerGroup().addTo(map);
        focusDetectedLocation();
    }

    function renderMap(stations, weatherLocations) {
        initMap();
        markerLayer.clearLayers();

        (stations || []).forEach((station) => {
            if (station.latitude == null || station.longitude == null) return;
            const colorMap = {
                DANGER: "#ef4444",
                WARNING: "#f97316",
                ALERT: "#eab308",
                NORMAL: "#22c55e",
                ERROR: "#94a3b8",
            };
            const color = colorMap[String(station.water_level_indicator || "NORMAL").toUpperCase()] || "#38bdf8";
            L.circleMarker([station.latitude, station.longitude], {
                radius: 8,
                color,
                fillColor: color,
                fillOpacity: 0.85,
                weight: 2,
            })
                .bindPopup(`<strong>${station.station_name}</strong><br>${station.water_level_indicator || "UNKNOWN"}<br>${formatNumber(station.water_level_current, " m")}`)
                .addTo(markerLayer);
        });

        Object.entries(LOCATION_COORDS).forEach(([name, coords]) => {
            L.circleMarker([coords.lat, coords.lng], {
                radius: 6,
                color: "#22d3ee",
                fillColor: "#22d3ee",
                fillOpacity: 0.35,
                weight: 1,
            })
                .bindPopup(`<strong>${name}</strong><br>Tracked forecast district`)
                .addTo(markerLayer);
        });

        if (weatherLocations && weatherLocations.length > 0 && !detectedSupportedLocation) {
            map.setView([3.1, 101.6], 10);
        }
    }

    function renderFeedHealth(payload) {
        const weatherErrors = payload.weather?.parse_errors || 0;
        const floodErrors = payload.flood?.parse_errors || 0;
        const errors = payload.errors || [];
        const lines = [
            `Weather cache: ${payload.weather?.cache_status || "unknown"}`,
            `Flood cache: ${payload.flood?.cache_status || "unknown"}`,
            `Schema parse skips: weather ${weatherErrors}, flood ${floodErrors}`,
        ];
        if (errors.length > 0) {
            lines.push(`Upstream issues: ${errors.join(" | ")}`);
        } else {
            lines.push("Upstream fetch: OK");
        }
        elements.feedHealth.textContent = lines.join(" · ");
    }

    function applyPayload(payload) {
        updateStatusPills(payload);
        renderSummary(payload.summary || {}, Boolean(payload.degraded_mode));
        lastWeatherLocations = payload.weather?.locations || [];
        lastFloodStations = payload.flood?.stations || [];
        renderWeather(lastWeatherLocations);
        renderFloodTable(lastFloodStations);
        renderMap(lastFloodStations, lastWeatherLocations);
        renderFeedHealth(payload);

        elements.updatedAt.textContent = `Last updated: ${formatTimestamp(payload.generated_at)}`;

        if (payload.degraded_mode) {
            setAlert(
                "Dashboard is running in degraded mode. Showing the latest cached or partial official data while upstream feeds recover.",
                "warning",
            );
        } else if ((payload.errors || []).length > 0) {
            setAlert(payload.errors.join(" "), "warning");
        } else {
            setAlert("");
        }
    }

    async function loadDashboard({ manual = false, forceRefresh = true } = {}) {
        if (isLoading) return;
        isLoading = true;
        elements.refreshBtn.disabled = true;
        elements.refreshBtn.innerHTML = `<i class="bi bi-arrow-clockwise"></i> ${manual ? "Refreshing..." : "Loading..."}`;

        try {
            const endpoint = forceRefresh ? "/api/dashboard/live?refresh=true" : "/api/dashboard/live";
            const response = await fetch(endpoint, {
                headers: { Accept: "application/json" },
                cache: "no-store",
            });
            if (!response.ok) {
                throw new Error(`Dashboard API returned HTTP ${response.status}`);
            }
            const payload = await response.json();
            applyPayload(payload);
        } catch (error) {
            setAlert(`Unable to load live dashboard data: ${error.message}`, "danger");
            elements.livePill.className = PILL_WARN;
            elements.livePill.innerHTML = `<span class="h-1.5 w-1.5 rounded-full bg-amber-400"></span>Offline`;
        } finally {
            isLoading = false;
            elements.refreshBtn.disabled = false;
            elements.refreshBtn.innerHTML = `<i class="bi bi-arrow-clockwise"></i> Refresh`;
        }
    }

    function scheduleRefresh() {
        if (refreshTimer) window.clearInterval(refreshTimer);
        refreshTimer = window.setInterval(() => loadDashboard({ forceRefresh: true }), REFRESH_MS);
    }

    elements.refreshBtn.addEventListener("click", () => loadDashboard({ manual: true, forceRefresh: true }));
    elements.subscriptionForm.addEventListener("submit", submitDashboardSubscription);
    elements.subscriptionClose.addEventListener("click", dismissSubscriptionPrompt);
    elements.subscriptionSkip.addEventListener("click", dismissSubscriptionPrompt);
    elements.subscriptionBackdrop.addEventListener("click", dismissSubscriptionPrompt);
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !elements.subscriptionModal.classList.contains("hidden")) {
            dismissSubscriptionPrompt();
        }
    });
    restoreSelectedLocation();
    requestLocationOnDashboardLoad();
    loadDashboard();
    scheduleRefresh();
    window.setTimeout(showSubscriptionPrompt, 250);
})();
