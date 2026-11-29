const API_BASE = "http://127.0.0.1:8000";

// Application State
let presets = [];
let vectorField = null;
let trajectories = []; // Stores multiple trajectories clicked on the canvas
let equilibria = [];

const TRAJECTORY_COLORS = ["#38bdf8", "#f472b6", "#a78bfa", "#34d399", "#fbbf24", "#fb923c"];

// DOM Elements
const presetSelect = document.getElementById("preset-select");
const presetDesc = document.getElementById("preset-desc");
const dxInput = document.getElementById("dx-input");
const dyInput = document.getElementById("dy-input");
const paramsContainer = document.getElementById("params-container");
const x0Input = document.getElementById("x0-input");
const y0Input = document.getElementById("y0-input");
const tmaxInput = document.getElementById("tmax-input");
const xminInput = document.getElementById("xmin-input");
const xmaxInput = document.getElementById("xmax-input");
const yminInput = document.getElementById("ymin-input");
const ymaxInput = document.getElementById("ymax-input");
const errorBanner = document.getElementById("error-banner");
const equilibriaList = document.getElementById("equilibria-list");
const cursorCoords = document.getElementById("cursor-coords");

const phaseCanvas = document.getElementById("phase-canvas");
const phaseCtx = phaseCanvas.getContext("2d");
const tsCanvas = document.getElementById("timeseries-canvas");
const tsCtx = tsCanvas.getContext("2d");

// --- Save Custom Preset ---
const saveNameInput = document.getElementById("save-name-input");
const saveDescInput = document.getElementById("save-desc-input");
const saveSuccess = document.getElementById("save-success");

// --- Coordinate Transformations (World Math <-> Screen Pixels) ---
function getBounds() {
    return {
        xMin: parseFloat(xminInput.value),
        xMax: parseFloat(xmaxInput.value),
        yMin: parseFloat(yminInput.value),
        yMax: parseFloat(ymaxInput.value),
    };
}

function worldToScreen(wx, wy) {
    const { xMin, xMax, yMin, yMax } = getBounds();
    const px = ((wx - xMin) / (xMax - xMin)) * phaseCanvas.width;
    const py = phaseCanvas.height - ((wy - yMin) / (yMax - yMin)) * phaseCanvas.height;
    return { px, py };
}

function screenToWorld(px, py) {
    const { xMin, xMax, yMin, yMax } = getBounds();
    const wx = xMin + (px / phaseCanvas.width) * (xMax - xMin);
    const wy = yMin + ((phaseCanvas.height - py) / phaseCanvas.height) * (yMax - yMin);
    return { wx, wy };
}

// -- Parameter UI Helpers ---
function renderParamRows(paramsObj) {
    paramsContainer.innerHTML = "";
    Object.entries(paramsObj).forEach(([key, val]) => addParamRow(key, val));
}

function addParamRow(name = "", value = 1.0) {
    if (!paramsContainer) return;
    const row = document.createElement("div");
    row.className = "param-row";
    row.innerHTML = `
        <input type="text" class="param-name" placeholder="name" value="${name}" />
        <input type="number" class="param-val" step="0.1" value="${value}" />
        <button type="button" class="btn-small remove-param">&#x2715;</button>
    `;
    row.querySelector(".remove-param").addEventListener("click", () => row.remove());
    paramsContainer.appendChild(row);
}

function readParamsFromUI() {
    const params = {};
    document.querySelectorAll(".param-row").forEach((row) => {
        const name = row.querySelector(".param-name").value.trim();
        const val = parseFloat(row.querySelector(".param-val").value);
        if (name && !Number.isNaN(val)) {
            params[name] = val;
        }
    });
    return params;
}

// --- API Calls ---
async function loadPresets() {
    try {
        const res = await fetch(`${API_BASE}/api/presets`);
        presets = await res.json();
        presetSelect.innerHTML = `<option value="">-- Custom System --</option>`;
        presets.forEach((p, idx) => {
            const opt = document.createElement("option");
            opt.value = idx;
            opt.textContent = p.name;
            presetSelect.appendChild(opt);
        });

        if (presets.length > 0) {
            presetSelect.value = "0";
            applyPreset(presets[0]);
        }
    } catch {
        showError("Cannot reach FastAPI backend. Ensure Uvicorn is running on port 8000.");
    }
}

function applyPreset(preset) {
    presetDesc.textContent = preset.description || "";
    dxInput.value = preset.dx_dt;
    dyInput.value = preset.dy_dt;
    renderParamRows(preset.default_params || {});
    x0Input.value = preset.default_initial[0];
    y0Input.value = preset.default_initial[1];
    xminInput.value = preset.x_range[0];
    xmaxInput.value = preset.x_range[1];
    yminInput.value = preset.y_range[0];
    ymaxInput.value = preset.y_range[1];
    trajectories = [];
    runFullSimulation(true);
}

async function runFullSimulation(analyze = true) {
    hideError();
    const { xMin, xMax, yMin, yMax } = getBounds();
    const payload = {
        dx_dt: dxInput.value.trim(),
        dy_dt: dyInput.value.trim(),
        params: readParamsFromUI(),
        initial_state: [parseFloat(x0Input.value), parseFloat(y0Input.value)],
        t_span: [0.0, parseFloat(tmaxInput.value)],
        num_points: 500,
        x_range: [xMin, xMax],
        y_range: [yMin, yMax],
        grid_size: 22,
    };

    try {
        const simRes = await fetch(`${API_BASE}/api/simulate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });

        if (!simRes.ok) {
            const err = await simRes.json();
            throw new Error(err.detail || "Simulation Failed");
        }

        const simData = await simRes.json();
        vectorField = simData.vector_field;
        trajectories.push(simData.trajectory);

        if (analyze) {
            const anaRes = await fetch(`${API_BASE}/api/analyze`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    dx_dt: payload.dx_dt,
                    dy_dt: payload.dy_dt,
                    params: payload.params,
                }),
            });
            if (anaRes.ok) {
                const anaData = await anaRes.json();
                equilibria = anaData.equilibria;
                renderEquilibriaList();
            }
        }

        drawPhasePortrait();
        drawTimeSeries(simData.trajectory);
    } catch (err) {
        showError(err.message);
    }
}

// --- Rendering ---
function drawPhasePortrait() {
    const w = phaseCanvas.width;
    const h = phaseCanvas.height;
    phaseCtx.clearRect(0, 0, w, h);

    // 1. Coordinate Axes
    const origin = worldToScreen(0, 0);
    phaseCtx.strokeStyle = "#334155";
    phaseCtx.lineWidth = 1.5;
    phaseCtx.beginPath();
    phaseCtx.moveTo(0, origin.py);
    phaseCtx.lineTo(w, origin.py);
    phaseCtx.moveTo(origin.px, 0);
    phaseCtx.lineTo(origin.px, h);
    phaseCtx.stroke();

    // 2. Normalized Vector Field Arrows
    if (vectorField) {
        const { X, Y, U, V, magnitude } = vectorField;
        phaseCtx.strokeStyle = "rgba(148, 163, 184, 0.45)";
        phaseCtx.lineWidth = 1.2;

        for (let i = 0; i < X.length; i++) {
            for (let j = 0; j < X[i].length; j++) {
                const mag = magnitude[i][j];
                if (mag < 1e-9) continue;

                const { px, py } = worldToScreen(X[i][j], Y[i][j]);
                const nx = U[i][j] / mag;
                const ny = -V[i][j] / mag; // Flip Y for screen coordinates
                const len = 14;

                const endX = px + nx * len;
                const endY = py + ny * len;

                phaseCtx.beginPath();
                phaseCtx.moveTo(px, py);
                phaseCtx.lineTo(endX, endY);
                phaseCtx.stroke();

                // Arrowhead
                const angle = Math.atan2(ny, nx);
                phaseCtx.beginPath();
                phaseCtx.moveTo(endX, endY);
                phaseCtx.lineTo(endX - 4 * Math.cos(angle - 0.5), endY - 4 * Math.sin(angle - 0.5));
                phaseCtx.moveTo(endX, endY);
                phaseCtx.lineTo(endX - 4 * Math.cos(angle + 0.5), endY - 4 * Math.sin(angle + 0.5));
                phaseCtx.stroke();
            }
        }
    }

    // 3. Trajectories
    trajectories.forEach((traj, idx) => {
        const color = TRAJECTORY_COLORS[idx % TRAJECTORY_COLORS.length];
        phaseCtx.strokeStyle = color;
        phaseCtx.lineWidth = 2.2;
        phaseCtx.beginPath();

        for (let i = 0; i < traj.x.length; i++) {
            const { px, py } = worldToScreen(traj.x[i], traj.y[i]);
            if (i === 0) phaseCtx.moveTo(px, py);
            else phaseCtx.lineTo(px, py);
        }
        phaseCtx.stroke();

        // Mark initial point (x0, y0)
        const start = worldToScreen(traj.x[0], traj.y[0]);
        phaseCtx.fillStyle = color;
        phaseCtx.beginPath();
        phaseCtx.arc(start.px, start.py, 4, 0, Math.PI * 2);
        phaseCtx.fill();
    });

    // 4. Equilibrium Points
    equilibria.forEach((eq) => {
        const { px, py } = worldToScreen(eq.x, eq.y);
        const isStable = eq.classification.startsWith("Stable");
        phaseCtx.fillStyle = isStable ? "#22c55e" : "#ef4444";
        phaseCtx.strokeStyle = "#ffffff";
        phaseCtx.lineWidth = 1.5;

        phaseCtx.beginPath();
        phaseCtx.arc(px, py, 6, 0, Math.PI * 2);
        phaseCtx.fill();
        phaseCtx.stroke();
    });    
}

function drawTimeSeries(traj) {
    const w = tsCanvas.width;
    const h = tsCanvas.height;
    tsCtx.clearRect(0, 0, w, h);
    if (!traj || traj.t.length === 0) return;

    const allVals = [...traj.x, ...traj.y];
    const minVal = Math.min(...allVals);
    const maxVal = Math.max(...allVals);
    const pad = (maxVal - minVal) * 0.1 || 1;
    const yLow = minVal - pad;
    const yHigh = maxVal + pad;
    const tMax = traj.t[traj.t.length - 1] || 1;

    const plotCurve = (arr, color) => {
        tsCtx.strokeStyle = color;
        tsCtx.lineWidth = 2;
        tsCtx.beginPath();
        arr.forEach((val, i) => {
            const px = (traj.t[i] / tMax) * w;
            const py = h - ((val - yLow) / (yHigh - yLow)) * h;
            if (i === 0) tsCtx.moveTo(px,py);
            else tsCtx.lineTo(px, py);
        });
        tsCtx.stroke();
    };

    plotCurve(traj.x, "#38bdf8");
    plotCurve(traj.y, "#f472b6");
}

function renderEquilibriaList() {
    if (equilibria.length === 0) {
        equilibriaList.innerHTML = `<p class="hint-text">No real analytical equilibria found.</p>`;
        return;
    }
    equilibriaList.innerHTML = equilibria
        .map(
            (eq) => `
            <div class="eq-card">
                <strong>(${eq.x.toFixed(2)}, ${eq.y.toFixed(2)})</strong> - ${eq.classification}
            </div>`
        )
        .join("");
}

function showError(msg) {
    errorBanner.textContent = msg;
    errorBanner.classList.remove("hidden");
}

function hideError() {
    errorBanner.classList.add("hidden");
}

// --- Event Listeners ---
presetSelect.addEventListener("change", () => {
    const idx = presetSelect.value;
    if (idx !== "") applyPreset(presets[parseInt(idx, 10)]);
});

document.getElementById("add-param-btn").addEventListener("click", () => addParamRow());
document.getElementById("run-btn").addEventListener("click", () => {
    trajectories = [];
    runFullSimulation(true);
});
document.getElementById("clear-btn").addEventListener("click", () => {
    trajectories = [];
    drawPhasePortrait();
});

phaseCanvas.addEventListener("mousemove", (e) => {
    const rect = phaseCanvas.getBoundingClientRect();
    const scaleX = phaseCanvas.width / rect.width;
    const scaleY = phaseCanvas.height / rect.height;
    const { wx, wy } = screenToWorld((e.clientX - rect.left) * scaleX, (e.clientY - rect.top) * scaleY);
    cursorCoords.textContent = `(${wx.toFixed(2)}, ${wy.toFixed(2)})`;
});

phaseCanvas.addEventListener("click", (e) => {
    const rect = phaseCanvas.getBoundingClientRect();
    const scaleX = phaseCanvas.width / rect.width;
    const scaleY = phaseCanvas.height / rect.height;
    const { wx, wy } = screenToWorld((e.clientX-rect.left) * scaleX, (e.clientY - rect.top) * scaleY);

    x0Input.value = wx.toFixed(2);
    y0Input.value = wy.toFixed(2);
    runFullSimulation(false); // Add new trajectory without resetting existing ones    
});

async function saveCustomPreset() {
    hideError();
    saveSuccess.classList.add("hidden");

    const name = saveNameInput.value.trim();
    if (!name) {
        showError("Please enter a name for your preset before saving.")
        return;
    }

    const { xMin, xMax, yMin, yMax } = getBounds();
    const payload = {
        name,
        description: saveDescInput.value.trim() || null,
        dx_dt: dxInput.value.trim(),
        dy_dt: dyInput.value.trim(),
        default_params: readParamsFromUI(),
        default_initial: [parseFloat(x0Input.value), parseFloat(y0Input.value)],
        x_range: [xMin, xMax],
        y_range: [yMin, yMax],
    };

    try {
        const res= await fetch(`${API_BASE}/api/presets`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });

        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || "Failed to save preset");
        }

        const saved = await res.json();

        // Add newly saved preset to local array and dropdown without losing current canvas
        presets.push(saved);
        const opt = document.createElement("option");
        opt.value = presets.length - 1;
        opt.textContent = saved.name;
        presetSelect.appendChild(opt);
        presetSelect.value = String(presets.length - 1);

        saveNameInput.value = "";
        saveDescInput.value = "";
        saveSuccess.textContent = `Saved "${saved.name}" to SQLite`;
        saveSuccess.classList.remove("hidden");
    } catch (err) {
        showError(err.message);
    }
}

document.getElementById("save-preset-btn").addEventListener("click", saveCustomPreset);

// Initialize on load

loadPresets();