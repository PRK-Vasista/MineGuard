/*
 * Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
 * MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
 */

const POLL_MS = 2000;

const TIER_CLASS = {
  SAFE: "safe",
  WATCH: "watch",
  WARNING: "warning",
  CRITICAL: "critical",
  EMERGENCY: "emergency",
};

const els = {
  mqttBadge: document.getElementById("mqtt-badge"),
  serialBadge: document.getElementById("serial-badge"),
  clockBadge: document.getElementById("clock-badge"),
  alertBanner: document.getElementById("alert-banner"),
  alertBannerText: document.getElementById("alert-banner-text"),
  fleetMsi: document.getElementById("fleet-msi"),
  fleetTierSummary: document.getElementById("fleet-tier-summary"),
  fleetPreAlerts: document.getElementById("fleet-pre-alerts"),
  fleetWorst: document.getElementById("fleet-worst"),
  tierSafe: document.getElementById("tier-safe"),
  tierWatch: document.getElementById("tier-watch"),
  tierWarning: document.getElementById("tier-warning"),
  tierCritical: document.getElementById("tier-critical"),
  tierEmergency: document.getElementById("tier-emergency"),
  statReadings: document.getElementById("stat-readings"),
  statDevices: document.getElementById("stat-devices"),
  statAlerts: document.getElementById("stat-alerts"),
  statLast: document.getElementById("stat-last"),
  vestGrid: document.getElementById("vest-grid"),
  alertList: document.getElementById("alert-list"),
  incidentList: document.getElementById("incident-list"),
  evacList: document.getElementById("evac-list"),
  zoneList: document.getElementById("zone-list"),
  shiftReportBtn: document.getElementById("shift-report-btn"),
  refreshBtn: document.getElementById("refresh-btn"),
};

function setBadge(el, label, state) {
  el.textContent = label;
  el.classList.remove("ok", "warn", "err");
  if (state) el.classList.add(state);
}

async function fetchJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function formatTime(iso) {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

function formatValue(v, suffix = "") {
  if (v === null || v === undefined || Number(v) < 0) return "—";
  return `${Number(v).toFixed(1)}${suffix}`;
}

function msiClass(msi) {
  if (msi >= 80) return "safe";
  if (msi >= 60) return "watch";
  if (msi >= 40) return "warning";
  if (msi >= 20) return "critical";
  return "emergency";
}

function trendIcon(trend) {
  if (trend === "rising") return "↑";
  if (trend === "falling") return "↓";
  return "→";
}

function renderFleet(fleetData) {
  const fleet = fleetData.fleet || {};
  const vests = fleetData.vests || [];

  if (!vests.length) {
    els.fleetMsi.textContent = "—";
    els.fleetTierSummary.textContent = "No vests online";
    els.fleetPreAlerts.textContent = "0";
    els.fleetWorst.textContent = "—";
    ["Safe", "Watch", "Warning", "Critical", "Emergency"].forEach((k) => {
      const el = els[`tier${k}`];
      if (el) el.textContent = "0";
    });
    return;
  }

  els.fleetMsi.textContent = fleet.fleet_msi ?? "—";
  els.fleetMsi.className = msiClass(fleet.fleet_msi ?? 0);
  els.fleetTierSummary.textContent = `${fleet.active_vests} vest(s) · worst tier ${fleet.highest_risk_tier ?? "—"}`;
  els.fleetPreAlerts.textContent = fleet.pre_alert_count ?? 0;
  els.fleetWorst.textContent = fleet.highest_risk_device
    ? `${fleet.highest_risk_device} (${fleet.highest_risk_msi})`
    : "—";

  const counts = fleet.tier_counts || {};
  els.tierSafe.textContent = counts.SAFE ?? 0;
  els.tierWatch.textContent = counts.WATCH ?? 0;
  els.tierWarning.textContent = counts.WARNING ?? 0;
  els.tierCritical.textContent = counts.CRITICAL ?? 0;
  els.tierEmergency.textContent = counts.EMERGENCY ?? 0;
}

function renderVests(devices, safetyMap) {
  if (!devices.length) {
    els.vestGrid.innerHTML = '<p class="empty">No vests reporting yet. Check MQTT broker or enable serial ingest.</p>';
    return;
  }

  const anyAlert = devices.some((d) => d.alert);
  const anyPreAlert = Object.values(safetyMap).some((s) => s.pre_alert);
  if (anyAlert || anyPreAlert) {
    const names = devices
      .filter((d) => d.alert || (safetyMap[d.device_id] && safetyMap[d.device_id].pre_alert))
      .map((d) => d.device_id)
      .join(", ");
    els.alertBanner.classList.remove("hidden");
    els.alertBannerText.textContent = `Attention required on: ${names}`;
  } else {
    els.alertBanner.classList.add("hidden");
  }

  els.vestGrid.innerHTML = devices.map((d) => {
    const s = safetyMap[d.device_id] || {};
    const tier = s.risk_tier || (d.alert ? "CRITICAL" : "SAFE");
    const msi = s.msi != null ? Number(s.msi).toFixed(1) : "—";
    const tierCls = TIER_CLASS[tier] || "safe";
    const preAlert = s.pre_alert ? `<div class="pre-alert">MineGuard Pulse: ${s.pre_alert_reason || "Rising trend"}</div>` : "";

    return `
    <article class="vest-card ${tierCls} ${d.alert ? "alert" : ""}">
      <h3>
        <span>${d.device_id}</span>
        <span class="badge tier-${tierCls}">${tier}</span>
      </h3>
      <div class="msi-row">
        <div class="msi-gauge ${msiClass(Number(s.msi) || 0)}">
          <span class="msi-value">${msi}</span>
          <span class="msi-label">MSI</span>
        </div>
        <div class="vest-meta">
          ${d.source.toUpperCase()} · ${formatTime(d.recorded_at)}<br>
          MQ-2 ${trendIcon(s.mq2_trend)} · CO ${trendIcon(s.mq7_trend)} · H₂S ${trendIcon(s.mq136_trend)}
        </div>
      </div>
      ${preAlert}
      <div class="metric-grid">
        <div class="metric"><span class="name">Methane (MQ-2)</span><span class="value">${formatValue(d.mq2_ppm, " ppm")}</span></div>
        <div class="metric"><span class="name">CO (MQ-7)</span><span class="value">${formatValue(d.mq7_ppm, " ppm")}</span></div>
        <div class="metric"><span class="name">Air quality (MQ-135)</span><span class="value">${formatValue(d.mq135_ppm, " ppm")}</span></div>
        <div class="metric"><span class="name">H₂S (MQ-136)</span><span class="value">${formatValue(d.mq136_ppm, " ppm")}</span></div>
        <div class="metric"><span class="name">Temperature</span><span class="value">${formatValue(d.temp_c, " °C")}</span></div>
        <div class="metric"><span class="name">Humidity</span><span class="value">${formatValue(d.hum_pct, " %")}</span></div>
      </div>
    </article>`;
  }).join("");
}

function renderAlerts(alerts) {
  if (!alerts.length) {
    els.alertList.innerHTML = '<li class="empty">No alerts recorded yet.</li>';
    return;
  }
  els.alertList.innerHTML = alerts.map((a) => `
    <li>
      <div class="time">${a.device_id} · ${formatTime(a.recorded_at)}</div>
      <div class="msg">${a.message}</div>
    </li>
  `).join("");
}

function renderIncidents(incidents) {
  if (!incidents.length) {
    els.incidentList.innerHTML = '<li class="empty">No incidents logged yet.</li>';
    return;
  }
  els.incidentList.innerHTML = incidents.map((i) => `
    <li>
      <div class="time">${i.device_id} · ${i.incident_type} · ${formatTime(i.recorded_at)}</div>
      <div class="msg">${i.summary}</div>
      <div class="incident-tier tier-${(TIER_CLASS[i.risk_tier] || "watch")}">${i.risk_tier} · MSI ${i.msi != null ? Number(i.msi).toFixed(1) : "—"}</div>
    </li>
  `).join("");
}

function renderEvacuation(priorities) {
  if (!priorities.length) {
    els.evacList.innerHTML = '<li class="empty">No vests ranked yet.</li>';
    return;
  }
  els.evacList.innerHTML = priorities.map((p) => `
    <li class="evac-item tier-${TIER_CLASS[p.risk_tier] || "watch"}">
      <div class="evac-rank">#${p.rank}</div>
      <div class="evac-body">
        <strong>${p.device_id}</strong>
        <span class="evac-action">${p.action}</span>
        <span class="evac-meta">Score ${p.priority_score} · MSI ${Number(p.msi).toFixed(1)} · Δ baseline ${p.baseline_deviation}</span>
      </div>
    </li>
  `).join("");
}

function renderZones(zones) {
  if (!zones.length) {
    els.zoneList.innerHTML = '<li class="empty">No zone events detected.</li>';
    return;
  }
  els.zoneList.innerHTML = zones.map((z) => `
    <li>
      <div class="time">${z.event_type} · ${z.severity} · ${formatTime(z.detected_at)}</div>
      <div class="msg">${z.summary}</div>
      <div class="incident-tier">${(z.affected_devices || []).join(", ")}</div>
    </li>
  `).join("");
}

async function downloadShiftReport() {
  try {
    const report = await fetchJson("/api/reports/shift?hours=8");
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `mineguard-shift-report-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    console.error("Shift report failed", err);
    alert("Could not generate shift report.");
  }
}

async function refreshDashboard() {
  try {
    const [health, stats, devices, alerts, fleetData, incidents, evacuation, zones] = await Promise.all([
      fetchJson("/api/health"),
      fetchJson("/api/stats"),
      fetchJson("/api/readings/latest"),
      fetchJson("/api/alerts?limit=20"),
      fetchJson("/api/safety/fleet"),
      fetchJson("/api/incidents?limit=20"),
      fetchJson("/api/intelligence/evacuation"),
      fetchJson("/api/intelligence/zones?limit=10"),
    ]);

    if (health.mqtt_enabled) {
      setBadge(els.mqttBadge, health.mqtt_connected ? "MQTT online" : "MQTT offline", health.mqtt_connected ? "ok" : "err");
    } else {
      setBadge(els.mqttBadge, "MQTT disabled", "warn");
    }

    if (health.serial_enabled) {
      setBadge(els.serialBadge, health.serial_connected ? "Serial online" : "Serial offline", health.serial_connected ? "ok" : "warn");
    } else {
      setBadge(els.serialBadge, "Serial disabled", null);
    }

    els.statReadings.textContent = stats.total_readings ?? "0";
    els.statDevices.textContent = stats.active_devices ?? "0";
    els.statAlerts.textContent = stats.total_alerts ?? "0";
    els.statLast.textContent = formatTime(stats.last_reading_at);

    const safetyMap = {};
    (fleetData.vests || []).forEach((v) => { safetyMap[v.device_id] = v; });

    renderFleet(fleetData);
    renderVests(devices, safetyMap);
    renderAlerts(alerts);
    renderIncidents(incidents);
    renderEvacuation(evacuation.priorities || []);
    renderZones(zones);
  } catch (err) {
    console.error(err);
    setBadge(els.mqttBadge, "API error", "err");
  }
}

function tickClock() {
  els.clockBadge.textContent = new Date().toLocaleTimeString();
}

els.refreshBtn.addEventListener("click", refreshDashboard);
els.shiftReportBtn.addEventListener("click", downloadShiftReport);
tickClock();
setInterval(tickClock, 1000);
refreshDashboard();
setInterval(refreshDashboard, POLL_MS);
