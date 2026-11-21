const $ = id => document.getElementById(id);

const state = {
  moisture: 32, temperature: 26, tank: 78, pumpOn: false,
  start: 35, stop: 60, history: [], timer: null
};

function safe(text) {
  return String(text).replace(/[&<>"']/g, c => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  })[c]);
}

function log(title, detail, type = "green") {
  state.history.unshift({title, detail, type, time: new Date().toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"})});
  state.history = state.history.slice(0, 6);
  drawHistory();
}

function drawHistory() {
  const list = $("activityList");
  if (!state.history.length) {
    list.innerHTML = '<div class="empty-history">Your activity timeline is clear.</div>';
    return;
  }
  const symbols = {green:"✓", blue:"↻", orange:"!"};
  list.innerHTML = state.history.map(x => `
    <div class="activity-row">
      <div class="activity-icon ${x.type}">${symbols[x.type] || "•"}</div>
      <div class="activity-copy"><strong>${safe(x.title)}</strong><p>${safe(x.detail)}</p></div>
      <span class="activity-time">${safe(x.time)}</span>
    </div>`).join("");
}

function updateBar(id, value, max = 100) {
  $(id).style.width = `${Math.max(0, Math.min(100, value / max * 100))}%`;
}

function renderSensors() {
  $("moisture").textContent = Math.round(state.moisture);
  $("temperature").textContent = Math.round(state.temperature);
  $("tank").textContent = Math.round(state.tank);
  $("artMoisture").textContent = `${Math.round(state.moisture)}%`;
  updateBar("moistureBar", state.moisture);
  updateBar("temperatureBar", state.temperature, 50);
  updateBar("tankBar", state.tank);

  $("moistureState").textContent = state.moisture < state.start ? "● LOW" : "● NORMAL";
  $("tankState").textContent = state.tank < 15 ? "● LOW WATER" : "● READY";
  $("tankText").textContent = state.tank < 15 ? "Refill needed" : state.tank < 35 ? "Refill soon" : "Sufficient";
  $("pump").textContent = state.pumpOn ? "ON" : "OFF";
  $("pumpState").textContent = state.pumpOn ? "● RUNNING" : "● STANDBY";
  $("pumpMessage").textContent = state.pumpOn ? "Water is being supplied" : "Waiting for an AI decision";
  $("pumpDot").style.background = state.pumpOn ? "#28c89b" : "#b3c0c2";
  $("pumpDot").style.boxShadow = state.pumpOn ? "0 0 0 5px #dcf8ed" : "none";
  $("pump").style.color = state.pumpOn ? "#159d78" : "#19383e";
  $("pumpState").style.color = state.pumpOn ? "#159d78" : "#84979b";
  document.querySelector(".metric-card:last-child").classList.toggle("pump-on", state.pumpOn);
  $("thresholdReadout").textContent = `${state.start}%`;
  $("waterReadout").textContent = `${Math.round(state.tank)}%`;
}

function decide() {
  let title, description, recommendation, label, type = "green";
  if (state.tank < 15) {
    state.pumpOn = false;
    title = "Your water tank needs attention.";
    description = "The safety check has paused irrigation because water availability is too low.";
    recommendation = "Refill the tank before starting another irrigation cycle.";
    label = "SAFETY ALERT"; type = "orange";
  } else if (state.pumpOn && state.moisture >= state.stop) {
    state.pumpOn = false;
    title = "Your soil has reached its target.";
    description = "The selected stopping threshold has been reached, so irrigation can finish.";
    recommendation = "Stop watering and continue monitoring soil moisture.";
    label = "TARGET REACHED";
  } else if (!state.pumpOn && state.moisture < state.start) {
    title = "Your field could use a little water.";
    description = "Soil moisture is below your chosen threshold. An irrigation cycle is recommended.";
    recommendation = "Run an irrigation cycle, then monitor the moisture reading as it rises.";
    label = "IRRIGATION RECOMMENDED"; type = "blue";
  } else if (state.pumpOn) {
    title = "Water is on its way to your crops.";
    description = "The irrigation simulation is increasing soil moisture and reducing tank level.";
    recommendation = "Let the cycle continue until the stopping threshold is reached.";
    label = "IRRIGATION IN PROGRESS"; type = "blue";
  } else {
    title = "Your field is looking steady.";
    description = "Current soil moisture is being monitored to help avoid unnecessary watering.";
    recommendation = "Keep monitoring. Irrigation is recommended when moisture falls below your start threshold.";
    label = "MONITORING FIELD";
  }
  $("decisionTitle").textContent = title;
  $("decisionDescription").textContent = description;
  $("recommendation").textContent = recommendation;
  $("decisionLabel").textContent = label;
  const banner = $("decisionBanner");
  banner.style.background = type === "orange" ? "#fff1e5" : type === "blue" ? "#eaf1ff" : "#e8f8f0";
  banner.style.color = type === "orange" ? "#bd742e" : type === "blue" ? "#4c75bc" : "#148768";
}

function render() { renderSensors(); decide(); }

function runCycle() {
  if (state.timer) { clearInterval(state.timer); state.timer = null; }
  if (state.tank < 15) {
    state.pumpOn = false;
    log("Irrigation paused for safety", "The tank level is below the minimum safe level.", "orange");
    render(); return;
  }
  if (state.moisture >= state.stop) {
    log("No irrigation needed", "Your soil is already at or above the stopping threshold.", "blue");
    render(); return;
  }
  state.pumpOn = true;
  log("Irrigation cycle started", "The simulated pump is supplying water to Field A.", "blue");
  render();
  state.timer = setInterval(() => {
    if (state.tank < 15 || state.moisture >= state.stop) {
      clearInterval(state.timer); state.timer = null; state.pumpOn = false;
      log("Irrigation cycle completed", "The simulation stopped the pump at its target or safety limit.", "green");
      render(); return;
    }
    state.moisture = Math.min(state.stop, state.moisture + 4);
    state.tank = Math.max(0, state.tank - 2);
    render();
    if (state.moisture >= state.stop) {
      clearInterval(state.timer); state.timer = null; state.pumpOn = false;
      log("Target moisture reached", `Soil moisture reached ${Math.round(state.moisture)}%. Pump switched off.`, "green");
      render();
    }
  }, 900);
}

function refreshSensors() {
  if (!state.pumpOn) state.moisture = Math.max(5, Math.min(90, state.moisture + (Math.random() * 4 - 2)));
  state.temperature = Math.max(15, Math.min(40, state.temperature + (Math.random() * 2 - 1)));
  log("Sensor readings refreshed", "The demonstration sensor values have been updated.", "blue");
  render();
}

function applyPolicy() {
  const start = Number($("startThreshold").value);
  const stop = Number($("stopThreshold").value);
  if (start >= stop) {
    $("policyFeedback").textContent = "Please set the stop threshold higher than the start threshold.";
    $("policyFeedback").style.color = "#bd742e"; return;
  }
  state.start = start; state.stop = stop;
  $("startValue").textContent = start; $("stopValue").textContent = stop;
  $("policyFeedback").textContent = `Saved: start below ${start}% and stop at ${stop}%.`;
  $("policyFeedback").style.color = "#138b72";
  log("Irrigation policy saved", `Start below ${start}%; stop at ${stop}%.`, "blue");
  render();
}

function resetPolicy() {
  if (state.timer) { clearInterval(state.timer); state.timer = null; }
  Object.assign(state, {moisture:32, temperature:26, tank:78, pumpOn:false, start:35, stop:60});
  $("startThreshold").value = 35; $("stopThreshold").value = 60;
  $("startValue").textContent = 35; $("stopValue").textContent = 60;
  $("policyFeedback").textContent = "Default settings restored.";
  log("Dashboard reset", "Sensor values and irrigation thresholds returned to defaults.", "blue");
  render();
}

$("runCycle").addEventListener("click", runCycle);
$("refresh").addEventListener("click", refreshSensors);
$("applyPolicy").addEventListener("click", applyPolicy);
$("resetPolicy").addEventListener("click", resetPolicy);
$("dryTest").addEventListener("click", () => {
  if (state.timer) { clearInterval(state.timer); state.timer = null; }
  state.pumpOn = false; state.moisture = 20;
  log("Dry soil test enabled", "Moisture set to 20% to demonstrate the irrigation recommendation.", "orange");
  render();
});
$("clearHistory").addEventListener("click", () => { state.history = []; drawHistory(); });
$("startThreshold").addEventListener("input", e => $("startValue").textContent = e.target.value);
$("stopThreshold").addEventListener("input", e => $("stopValue").textContent = e.target.value);

log("SmartFarm AI is ready", "Dashboard initialized. Demo sensor values are active.", "green");
render();
