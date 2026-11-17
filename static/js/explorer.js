const uploadForm = document.getElementById("upload-form");
const uploadStatus = document.getElementById("upload-status");

const explorerLayout = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: "#e8f1fb" },
    margin: { t: 30, r: 20, b: 60, l: 50 },
};

function updateStats(data) {
    document.getElementById("row-count").textContent = data.row_count.toLocaleString();
    document.getElementById("date-start").textContent = data.date_range.start?.slice(0, 10) || "N/A";
    document.getElementById("date-end").textContent = data.date_range.end?.slice(0, 10) || "N/A";
}

function renderClassBalance(data) {
    Plotly.newPlot("class-balance-chart", [
        {
            type: "bar",
            x: data.class_balance.labels,
            y: data.class_balance.values,
            marker: {
                color: ["#1565c0", "#ff6f00", "#4fc3f7", "#ffb74d"],
            },
        },
    ], {
        ...explorerLayout,
        yaxis: { title: "Count" },
        xaxis: { title: data.target_column || "Class" },
    }, { responsive: true, displayModeBar: false });
}

function renderCorrelation(data) {
    Plotly.newPlot("correlation-chart", [
        {
            type: "heatmap",
            z: data.correlation_matrix.values,
            x: data.correlation_matrix.features,
            y: data.correlation_matrix.features,
            colorscale: [
                [0, "#0d47a1"],
                [0.5, "#1565c0"],
                [1, "#ff6f00"],
            ],
            zmin: -1,
            zmax: 1,
        },
    ], {
        ...explorerLayout,
        margin: { t: 30, r: 20, b: 130, l: 130 },
    }, { responsive: true, displayModeBar: false });
}

function renderTimeSeries(data) {
    const lowRisk = data.time_series.filter((point) => point.flood_risk === "0" || point.flood_risk === "N/A");
    const highRisk = data.time_series.filter((point) => point.flood_risk !== "0" && point.flood_risk !== "N/A");

    Plotly.newPlot("timeseries-chart", [
        {
            type: "scatter",
            mode: "lines+markers",
            name: "Low / Normal",
            x: lowRisk.map((point) => point.timestamp),
            y: lowRisk.map((point) => point.precipitation),
            line: { color: "#4fc3f7", width: 2 },
            marker: { size: 5 },
        },
        {
            type: "scatter",
            mode: "lines+markers",
            name: "Flood Risk",
            x: highRisk.map((point) => point.timestamp),
            y: highRisk.map((point) => point.precipitation),
            line: { color: "#ff6f00", width: 2 },
            marker: { size: 6 },
        },
    ], {
        ...explorerLayout,
        xaxis: { title: "Timestamp" },
        yaxis: { title: data.precipitation_column || "Precipitation" },
    }, { responsive: true, displayModeBar: false });
}

uploadForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const fileInput = document.getElementById("dataset-file");
    if (!fileInput.files.length) {
        uploadStatus.textContent = "Please choose a CSV file first.";
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    uploadStatus.textContent = "Processing dataset...";

    try {
        const response = await fetch("/api/upload", {
            method: "POST",
            body: formData,
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Upload failed.");
        }

        updateStats(data);
        renderClassBalance(data);
        renderCorrelation(data);
        renderTimeSeries(data);
        uploadStatus.textContent = "Dataset analysis completed.";
    } catch (error) {
        uploadStatus.textContent = error.message;
    }
});
