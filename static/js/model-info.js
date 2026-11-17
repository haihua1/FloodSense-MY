(() => {
    const summary = document.getElementById("model-info-summary");
    const layout = {
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        font: { color: "#e8f1fb" },
    };

    function unavailable(id, message) {
        document.getElementById(id).innerHTML = `<div class="chart-empty-state"><i class="bi bi-bar-chart" aria-hidden="true"></i><span>${message}</span></div>`;
    }

    async function load() {
        try {
            const response = await fetch("/api/model-info");
            if (!response.ok) throw new Error();
            const data = await response.json();
            const model = data.model || {};
            const metrics = model.metrics || {};
            summary.innerHTML = [
                ["Algorithm", model.name || "Unavailable"],
                ["Test recall", metrics.recall != null ? `${(metrics.recall * 100).toFixed(1)}%` : "Unavailable"],
                ["Dataset period", data.dataset_period || "Unavailable"],
                ["Locations", (data.locations || []).join(", ") || "Unavailable"],
            ].map(([label, value]) => `<div class="rounded-xl border border-white/10 bg-slate-950/40 p-4"><p class="text-xs font-mono uppercase tracking-wider text-slate-500">${label}</p><p class="mt-2 text-sm font-semibold leading-relaxed text-slate-100">${value}</p></div>`).join("");

            const importance = data.feature_importance || [];
            if (importance.length) {
                Plotly.newPlot("feature-importance-chart", [{ type: "bar", orientation: "h", x: importance.slice().reverse().map((item) => item.importance), y: importance.slice().reverse().map((item) => item.feature), marker: { color: "#22d3ee" } }], {
                    ...layout, height: 430, margin: { t: 28, r: 34, b: 78, l: 225 },
                    xaxis: { title: { text: "Model usage", standoff: 18 }, nticks: 5 },
                    yaxis: { title: { text: "Weather input", standoff: 18 }, automargin: true },
                }, { responsive: true, displayModeBar: false });
            } else unavailable("feature-importance-chart", "Feature-importance data are unavailable.");

            const distribution = data.class_distribution || { labels: [], values: [] };
            if (distribution.values.length) {
                Plotly.newPlot("class-distribution-chart", [{ type: "bar", x: distribution.labels, y: distribution.values, marker: { color: ["#38bdf8", "#fb7185"] } }], {
                    ...layout, height: 430, margin: { t: 28, r: 34, b: 100, l: 82 },
                    xaxis: { title: { text: "Historical record type", standoff: 18 }, tickvals: distribution.labels, ticktext: ["No recorded flood event", "Recorded flood event"], tickangle: -12 },
                    yaxis: { title: { text: "Number of records", standoff: 16 }, nticks: 5 },
                }, { responsive: true, displayModeBar: false });
            } else unavailable("class-distribution-chart", "Training-label distribution is unavailable.");
        } catch {
            summary.innerHTML = `<p class="text-sm text-slate-400 sm:col-span-2 lg:col-span-4">Model information is temporarily unavailable.</p>`;
            unavailable("feature-importance-chart", "Model information is temporarily unavailable.");
            unavailable("class-distribution-chart", "Model information is temporarily unavailable.");
        }
    }

    load();
})();
