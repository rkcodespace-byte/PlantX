// ==========================================
// PLANTX - SMART AGRICULTURE SYSTEM
// ==========================================

const API = "/api";

const resources = {
    farmers: {
        title: "Farmers",
        fields: [
            ["farmer_code", "Farmer Code", "text", true],
            ["name", "Farmer Name", "text", true],
            ["phone", "Phone Number", "tel", true],
            ["email", "Email", "email"],
            ["address", "Address", "text"],
            ["village", "Village", "text"],
            ["district", "District", "text"],
            ["state", "State", "text"]
        ]
    },

    crops: {
        title: "Crops",
        fields: [
            ["crop_code", "Crop Code", "text", true],
            ["name", "Crop Name", "text", true],
            ["category", "Category", "text"],
            ["variety", "Variety", "text"],
            ["duration_days", "Duration (Days)", "number"]
        ]
    },

    lands: {
        title: "Lands",
        fields: [
            ["land_code", "Land Code", "text", true],
            ["farmer_id", "Farmer ID", "number", true],
            ["area_acres", "Area (Acres)", "number", true],
            ["soil_type", "Soil Type", "text"],
            ["irrigation_type", "Irrigation Type", "text"],
            ["location", "Location", "text"]
        ]
    },

    cultivations: {
        title: "Cultivations",
        fields: [
            ["cultivation_code", "Cultivation Code", "text", true],
            ["farmer_id", "Farmer ID", "number", true],
            ["land_id", "Land ID", "number", true],
            ["crop_id", "Crop ID", "number", true],
            ["season", "Season", "text"],
            ["sowing_date", "Sowing Date", "date"],
            ["harvest_date", "Harvest Date", "date"],
            ["expected_production", "Expected Production", "number"],
            ["actual_production", "Actual Production", "number"],
            ["yield_per_acre", "Yield Per Acre", "number"],
            ["status", "Status", "text"]
        ]
    },

    weather: {
        title: "Weather Records",
        fields: [
            ["record_date", "Record Date", "date", true],
            ["location", "Location", "text"],
            ["temperature", "Temperature (°C)", "number"],
            ["rainfall", "Rainfall (mm)", "number"],
            ["humidity", "Humidity (%)", "number"],
            ["soil_type", "Soil Type", "text"],
            ["soil_moisture", "Soil Moisture", "number"]
        ]
    },

    inventory: {
        title: "Inventory",
        fields: [
            ["inventory_code", "Inventory Code", "text", true],
            ["farmer_id", "Farmer ID", "number", true],
            ["crop_id", "Crop ID", "number", true],
            ["quantity", "Quantity", "number", true],
            ["unit", "Unit", "text"],
            ["storage_location", "Storage Location", "text"]
        ]
    },

    market: {
        title: "Market Prices",
        fields: [
            ["market_code", "Market Code", "text", true],
            ["crop_id", "Crop ID", "number", true],
            ["market_name", "Market Name", "text", true],
            ["district", "District", "text"],
            ["price_date", "Price Date", "date", true],
            ["min_price", "Minimum Price", "number"],
            ["max_price", "Maximum Price", "number"],
            ["modal_price", "Modal Price", "number"]
        ]
    }
};

let activePage = "dashboard";
let productionChart = null;
let seasonalChart = null;


// ==========================================
// 1. HELPER FUNCTIONS
// ==========================================

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

function showToast(message) {
    const toast = document.getElementById("toastMessage");

    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("show");

    setTimeout(() => {
        toast.classList.remove("show");
    }, 3000);
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, options);

    if (!response.ok) {
        let message = "Something went wrong";

        try {
            const error = await response.json();

            message = Array.isArray(error.detail)
                ? error.detail.map(item => item.msg).join(", ")
                : error.detail || message;

        } catch {
            message = response.statusText || message;
        }

        throw new Error(message);
    }

    return response.json();
}

function formatValue(value) {
    if (value === null || value === undefined || value === "") {
        return "-";
    }

    return escapeHTML(value);
}


// ==========================================
// 2. NAVIGATION
// ==========================================

function navigateTo(page) {
    const pageElement = document.getElementById(`page-${page}`);

    if (!pageElement) return;

    activePage = page;

    document.querySelectorAll(".page-section").forEach(section => {
        section.classList.remove("active");
    });

    document.querySelectorAll(".nav-link").forEach(link => {
        link.classList.remove("active");
    });

    pageElement.classList.add("active");

    const navLink = document.querySelector(
        `.nav-link[data-page="${page}"]`
    );

    if (navLink) {
        navLink.classList.add("active");
    }

    const title = page === "lands"
        ? "Land Management"
        : page === "cultivations"
            ? "Cultivation"
            : page === "weather"
                ? "Weather"
                : page === "market"
                    ? "Market Prices"
                    : page.charAt(0).toUpperCase() + page.slice(1);

    document.getElementById("pageTitle").textContent = title;

    document.getElementById("sidebar").classList.remove("open");

    if (resources[page]) {
        loadResource(page);
    }

    if (page === "dashboard") {
        loadDashboard();
    }

    if (page === "analytics") {
        loadAnalytics();
    }

    if (page === "reports") {
        loadDataSources();
    }
}


// ==========================================
// 3. DASHBOARD
// ==========================================

async function loadDashboard() {
    try {
        const data = await apiRequest(`${API}/dashboard/summary`);

        document.getElementById("statFarmers").textContent =
            data.farmers ?? 0;

        document.getElementById("statCrops").textContent =
            data.crops ?? 0;

        document.getElementById("statLand").innerHTML =
            `${escapeHTML(data.total_land_acres ?? 0)} <small>acres</small>`;

        document.getElementById("statInventory").textContent =
            data.total_inventory ?? 0;

        document.getElementById("statCultivations").textContent =
            data.cultivations ?? 0;

        document.getElementById("statProduction").textContent =
            data.total_production ?? 0;

        document.getElementById("apiStatus").textContent = "Connected";

        await loadProductionChart();

    } catch (error) {
        document.getElementById("apiStatus").textContent = "Offline";
        console.error("Dashboard error:", error);
    }
}


// ==========================================
// 4. PRODUCTION CHART
// ==========================================

async function loadProductionChart() {
    try {
        const records = await apiRequest(`${API}/cultivations`);

        const labels = records.map((item, index) =>
            `Record ${index + 1}`
        );

        const values = records.map(item =>
            Number(item.actual_production || 0)
        );

        const context = document.getElementById("productionChart");

        if (!context) return;

        if (productionChart) {
            productionChart.destroy();
        }

        productionChart = new Chart(context, {
            type: "bar",
            data: {
                labels,
                datasets: [{
                    label: "Production",
                    data: values,
                    backgroundColor: "#16a36a",
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });

    } catch (error) {
        console.error("Production chart error:", error);
    }
}


// ==========================================
// 5. RESOURCE FORM
// ==========================================

function renderResourceForm(resource) {
    const config = resources[resource];

    const fields = config.fields.map(field => {
        const [name, label, type, required] = field;

        return `
            <div class="col-md-4">
                <label class="form-label">${escapeHTML(label)}</label>

                <input
                    class="form-control"
                    type="${type}"
                    name="${name}"
                    ${required ? "required" : ""}
                    ${type === "number" ? 'step="any"' : ""}
                >
            </div>
        `;
    }).join("");

    return `
        <div class="panel">
            <h5>Add ${escapeHTML(config.title)} Record</h5>

            <form
                class="row g-3 mt-2"
                id="resourceForm"
                data-resource="${resource}"
            >
                ${fields}

                <div class="col-12">
                    <button type="submit" class="btn btn-green">
                        <i class="bi bi-plus-lg"></i>
                        Save Record
                    </button>

                    <button type="reset" class="btn btn-light ms-2">
                        Clear
                    </button>
                </div>
            </form>
        </div>
    `;
}


// ==========================================
// 6. RESOURCE TABLE
// ==========================================

function renderResourceTable(resource, records) {
    const config = resources[resource];

    const columns = [
        "id",
        ...config.fields.map(field => field[0])
    ];

    let tableRows = "";

    if (!records.length) {
        tableRows = `
            <tr>
                <td colspan="${columns.length + 1}" class="empty-state">
                    No records available. Add your first record above.
                </td>
            </tr>
        `;
    } else {
        tableRows = records.map(record => `
            <tr>
                ${columns.map(column => `
                    <td>${formatValue(record[column])}</td>
                `).join("")}

                <td>
                    <button
                        type="button"
                        class="action-btn delete-record"
                        data-resource="${resource}"
                        data-id="${Number(record.id)}"
                        title="Delete record"
                    >
                        <i class="bi bi-trash"></i>
                    </button>
                </td>
            </tr>
        `).join("");
    }

    return `
        <div class="table-card">
            <div class="table-card-header">
                <h5>
                    ${escapeHTML(config.title)} Records (${records.length})
                </h5>

                <input
                    class="form-control table-search"
                    id="tableSearch"
                    placeholder="Search records..."
                >
            </div>

            <div class="table-wrap">
                <table class="table table-hover">
                    <thead>
                        <tr>
                            ${columns.map(column => `
                                <th>
                                    ${escapeHTML(
                                        column.replaceAll("_", " ").toUpperCase()
                                    )}
                                </th>
                            `).join("")}
                            <th>ACTION</th>
                        </tr>
                    </thead>

                    <tbody id="tableBody">
                        ${tableRows}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}


// ==========================================
// 7. LOAD RESOURCE
// ==========================================

async function loadResource(resource) {
    const container = document.getElementById(`content-${resource}`);

    if (!container || !resources[resource]) return;

    container.innerHTML = `
        <div class="panel">
            <p class="mb-0">
                Loading ${escapeHTML(resources[resource].title)}...
            </p>
        </div>
    `;

    try {
        const records = await apiRequest(`${API}/${resource}`);

        // Do not update a page that the user has already left.
        if (activePage !== resource) return;

        container.innerHTML =
            renderResourceForm(resource) +
            renderResourceTable(resource, records);

    } catch (error) {
        if (activePage !== resource) return;

        container.innerHTML = `
            <div class="panel text-danger">
                ${escapeHTML(error.message)}
            </div>
        `;
    }
}


// ==========================================
// 8. SAVE RESOURCE
// ==========================================

async function saveResource(event, resource) {
    event.preventDefault();
    event.stopPropagation();

    const form = event.target;

    if (!resources[resource] || !form) return;

    const submitButton = form.querySelector(
        'button[type="submit"]'
    );

    if (submitButton) {
        submitButton.disabled = true;
        submitButton.innerHTML = "Saving...";
    }

    const formData = new FormData(form);
    const data = {};

    for (const [key, value] of formData.entries()) {
        if (value.trim() === "") {
            data[key] = null;
            continue;
        }

        const field = resources[resource].fields.find(
            item => item[0] === key
        );

        if (field && field[2] === "number") {
            data[key] = Number(value);
        } else {
            data[key] = value;
        }
    }

    try {
        const result = await apiRequest(`${API}/${resource}`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        showToast(result.message || "Record saved successfully");

        // Refresh only the module where the record was saved.
        if (activePage === resource) {
            await loadResource(resource);
        }

        // Refresh dashboard data without navigating to Dashboard.
        await loadDashboard();

    } catch (error) {
        showToast(error.message);

        if (submitButton) {
            submitButton.disabled = false;
            submitButton.innerHTML =
                '<i class="bi bi-plus-lg"></i> Save Record';
        }
    }
}


// ==========================================
// 9. DELETE RESOURCE
// ==========================================

async function deleteResource(resource, id) {
    if (!confirm("Are you sure you want to delete this record?")) {
        return;
    }

    try {
        const result = await apiRequest(
            `${API}/${resource}/${id}`,
            { method: "DELETE" }
        );

        showToast(result.message || "Record deleted successfully");

        if (activePage === resource) {
            await loadResource(resource);
        }

        await loadDashboard();

    } catch (error) {
        showToast(error.message);
    }
}


// ==========================================
// 10. ANALYTICS
// ==========================================

async function loadAnalytics() {
    try {
        const [
            production,
            yieldData,
            weather,
            market,
            seasonal
        ] = await Promise.all([
            apiRequest(`${API}/analytics/production`),
            apiRequest(`${API}/analytics/yield`),
            apiRequest(`${API}/analytics/weather`),
            apiRequest(`${API}/analytics/market-prices`),
            apiRequest(`${API}/analytics/seasonal`)
        ]);

        document.getElementById("analyticsAverage").textContent =
            production.average_production ??
            production.average_actual_production ?? 0;

        document.getElementById("analyticsYield").textContent =
            yieldData.average_yield ?? 0;

        document.getElementById("analyticsRainfall").textContent =
            `${weather.total_rainfall ?? 0} mm`;

        document.getElementById("analyticsPrice").textContent =
            `₹${market.average_price ?? market.average_modal_price ?? 0}`;

        document.getElementById("weatherSummary").innerHTML = `
            <div>
                <span>Weather Records</span>
                <strong>${weather.records ?? weather.total_records ?? 0}</strong>
            </div>

            <div>
                <span>Average Temperature</span>
                <strong>${weather.average_temperature ?? 0} °C</strong>
            </div>

            <div>
                <span>Total Rainfall</span>
                <strong>${weather.total_rainfall ?? 0} mm</strong>
            </div>

            <div>
                <span>Average Humidity</span>
                <strong>${weather.average_humidity ?? 0}%</strong>
            </div>
        `;

        const seasonalRecords = Array.isArray(seasonal)
            ? seasonal
            : seasonal.seasonal_data ?? seasonal.records ?? [];

        renderSeasonalChart(seasonalRecords);

    } catch (error) {
        console.error("Analytics error:", error);
        showToast(`Analytics: ${error.message}`);
    }
}


// ==========================================
// 11. SEASONAL CHART
// ==========================================

function renderSeasonalChart(records) {
    const context = document.getElementById("seasonChart");

    if (!context) return;

    const labels = records.map(item =>
        `${item.season ?? "Season"} ${item.year ?? ""}`.trim()
    );

    const values = records.map(item =>
        Number(item.total_production ?? item.production ?? 0)
    );

    if (seasonalChart) {
        seasonalChart.destroy();
    }

    seasonalChart = new Chart(context, {
        type: "line",
        data: {
            labels,
            datasets: [{
                label: "Seasonal Production",
                data: values,
                borderColor: "#16a36a",
                backgroundColor: "#16a36a22",
                fill: true,
                tension: 0.35
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: { beginAtZero: true }
            }
        }
    });
}


// ==========================================
// 12. LIVE WEATHER
// ==========================================

async function fetchLiveWeather(event) {
    event.preventDefault();

    const latitude = document.getElementById("latitude").value;
    const longitude = document.getElementById("longitude").value;

    const resultBox = document.getElementById("liveWeatherResult");

    resultBox.textContent = "Fetching weather...";

    try {
        const data = await apiRequest(
            `${API}/data-sources/weather?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}`
        );

        const current = data.current ?? data;

        resultBox.innerHTML = `
            <div class="system-info">
                <div>
                    <span>Temperature</span>
                    <strong>${formatValue(
                        current.temperature ?? current.temperature_2m
                    )} °C</strong>
                </div>

                <div>
                    <span>Humidity</span>
                    <strong>${formatValue(
                        current.humidity ?? current.relative_humidity_2m
                    )}%</strong>
                </div>

                <div>
                    <span>Precipitation</span>
                    <strong>${formatValue(
                        current.rainfall ?? current.precipitation
                    )} mm</strong>
                </div>

                <div>
                    <span>Observation Time</span>
                    <strong>${formatValue(
                        current.time ?? data.time
                    )}</strong>
                </div>

                <div>
                    <span>Source</span>
                    <strong>${formatValue(data.source ?? "Open-Meteo")}</strong>
                </div>
            </div>
        `;

    } catch (error) {
        resultBox.textContent = error.message;
    }
}


// ==========================================
// 13. DATA SOURCES
// ==========================================

async function loadDataSources() {
    const container = document.getElementById("dataSources");

    if (!container) return;

    try {
        const data = await apiRequest(`${API}/data-sources/markets`);

        const weatherSources = Array.isArray(data.weather)
            ? data.weather
            : [];

        const marketSources = Array.isArray(data.market)
            ? data.market
            : Array.isArray(data.agmarknet)
                ? data.agmarknet
                : [];

        const sources = [...weatherSources, ...marketSources];

        if (!sources.length) {
            container.textContent =
                "Data source information is not currently available.";
            return;
        }

        container.innerHTML = sources.map(source => `
            <div>
                <span>${formatValue(source.type)}</span>
                <strong>
                    <a
                        href="${escapeHTML(source.website ?? "#")}"
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        ${formatValue(source.name)}
                    </a>
                </strong>
            </div>
        `).join("");

    } catch (error) {
        container.textContent = error.message;
    }
}


// ==========================================
// 14. REPORT DOWNLOAD
// ==========================================

async function downloadReport(event) {
    event.preventDefault();

    const resource = document.getElementById("reportType").value;
    const format = document.getElementById("reportFormat").value;

    try {
        const response = await fetch(
            `${API}/reports/${resource}/${format}`
        );

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || "Report generation failed");
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;
        link.download = `plantx_${resource}.${format}`;

        document.body.appendChild(link);
        link.click();
        link.remove();

        URL.revokeObjectURL(url);

        showToast("Report downloaded successfully");

    } catch (error) {
        showToast(error.message);
    }
}


// ==========================================
// 15. EVENT LISTENERS
// ==========================================

document.addEventListener("DOMContentLoaded", () => {

    // Sidebar navigation
    document.querySelectorAll(".nav-link").forEach(button => {
        button.addEventListener("click", () => {
            navigateTo(button.dataset.page);
        });
    });

    // Mobile sidebar
    document.getElementById("menuToggle").addEventListener("click", () => {
        document.getElementById("sidebar").classList.toggle("open");
    });

    // Dynamic resource form submission.
    // This listener continues working even after the form is recreated.
    document.addEventListener("submit", event => {
        const form = event.target;

        if (form.id === "resourceForm") {
            event.preventDefault();

            const resource = form.dataset.resource;

            if (resource) {
                saveResource(event, resource);
            }
        }
    });

    // Dynamic delete buttons
    document.addEventListener("click", event => {
        const button = event.target.closest(".delete-record");

        if (!button) return;

        deleteResource(
            button.dataset.resource,
            button.dataset.id
        );
    });

    // Dynamic table search
    document.addEventListener("input", event => {
        if (event.target.id !== "tableSearch") return;

        const query = event.target.value.toLowerCase();

        const tableBody = document.getElementById("tableBody");

        if (!tableBody) return;

        tableBody.querySelectorAll("tr").forEach(row => {
            row.style.display = row.textContent
                .toLowerCase()
                .includes(query) ? "" : "none";
        });
    });

    // Live weather form
    document.getElementById("weatherLookupForm")
        .addEventListener("submit", fetchLiveWeather);

    // Report form
    document.getElementById("reportForm")
        .addEventListener("submit", downloadReport);

    // Initial dashboard
    navigateTo("dashboard");
});