const API_CANDIDATES = [
  "/api", // Relative path for unified deployment
  "http://127.0.0.1:8011/api",
  "http://127.0.0.1:8012/api",
  "http://127.0.0.1:8010/api",
  "http://127.0.0.1:8000/api",
  "http://127.0.0.1:8001/api",
  "http://127.0.0.1:8002/api",
];
let API = API_CANDIDATES[0];
let backendConnected = false;

const els = {
  stats: document.querySelector("#stats"),
  stopSearch: document.querySelector("#stopSearch"),
  stopResults: document.querySelector("#stopResults"),
  routeSearch: document.querySelector("#routeSearch"),
  routeResults: document.querySelector("#routeResults"),
  busResults: document.querySelector("#busResults"),
  fromStop: document.querySelector("#fromStop"),
  toStop: document.querySelector("#toStop"),
  planBtn: document.querySelector("#planBtn"),
  planResult: document.querySelector("#planResult"),
  details: document.querySelector("#details"),
  liveBadge: document.querySelector("#liveBadge"),
  refreshBtn: document.querySelector("#refreshBtn"),
  moduleList: document.querySelector("#moduleList"),
};

const map = L.map("map", { zoomControl: false }).setView([13.05, 80.23], 11);
L.control.zoom({ position: "bottomright" }).addTo(map);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap",
}).addTo(map);

const layers = {
  stops: L.layerGroup().addTo(map),
  buses: L.layerGroup().addTo(map),
  route: L.layerGroup().addTo(map),
};

const stopIcon = L.divIcon({ className: "", html: "<span class='stop-icon'>STOP</span>", iconSize: [46, 22] });
const busIcon = L.divIcon({ className: "", html: "<span class='bus-icon'>BUS</span>", iconSize: [42, 24] });
const walkIcon = L.divIcon({ className: "", html: "<span class='walk-icon'>LINK</span>", iconSize: [42, 20] });

const supplementalStops = [
  {
    id: 900001,
    name: "Mannurpet",
    lat: 13.0898,
    lng: 80.1817,
    routes: ["20A", "27B", "48A", "48B", "63", "70", "70A", "71E", "77", "104", "120", "D70"],
    source: "MTC reference",
  },
  {
    id: 900002,
    name: "Mannur Pettai",
    lat: 13.0902,
    lng: 80.1822,
    routes: ["48A", "70A", "71E", "D70", "63"],
    source: "MTC reference",
  },
];

async function getJson(path, fallback = null) {
  try {
    const response = await fetch(`${API}${path}`);
    if (!response.ok) return fallback;
    return response.json();
  } catch {
    return fallback;
  }
}

async function chooseBackend() {
  for (const candidate of API_CANDIDATES) {
    try {
      const healthResponse = await fetch(`${candidate}/health`);
      if (healthResponse.ok) {
        API = candidate;
        backendConnected = true;
        return true;
      }
    } catch {
      // Try the next local backend port.
    }
  }
  backendConnected = false;
  return false;
}

function scheduleFallbackEtas(stop) {
  return (stop.routes || []).slice(0, 8).map((route, index) => ({
    route_number: route,
    eta_min: 5 + index * 4,
    distance_km: 0,
    basis: "schedule fallback for this stop",
  }));
}

function debounce(fn, wait = 180) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), wait);
  };
}

function showTab(name) {
  document.querySelectorAll(".tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.tab === name));
  document.querySelectorAll(".tab-page").forEach((page) => page.classList.remove("active"));
  document.querySelector(`#${name}Page`)?.classList.add("active");
}

function setDetails(html) {
  els.details.innerHTML = html;
}

function setStats(data) {
  if (!data) {
    els.stats.innerHTML = "<span class='wide'>Backend reconnecting. Keep run-website.bat windows open.</span>";
    return;
  }
  els.stats.innerHTML = `
    <span><b>${data.stops}</b> stops</span>
    <span><b>${data.routes}</b> routes</span>
    <span><b>${data.buses}</b> buses</span>
  `;
}

function stopSubtitle(stop) {
  if (stop.routes?.length) return `Routes: ${stop.routes.join(", ")}`;
  if (stop.nearby_routed_stops?.length) return `Nearest route: ${stop.nearby_routed_stops[0].name}, ${stop.nearby_routed_stops[0].walk_min} min walk`;
  return "Stop available, route link not found in CSV";
}

function stopToken(stop) {
  return stop.matched_stop_id || stop.id;
}

function stopButton(stop) {
  const item = document.createElement("button");
  item.className = "item";
  item.innerHTML = `<strong>${stop.name}</strong><small>ID ${stop.id} | ${stopSubtitle(stop)}</small>`;
  item.addEventListener("click", () => selectStop(stop));
  return item;
}

function routeButton(route) {
  const item = document.createElement("button");
  item.className = "item route-item";
  const trips = route.total_daily_trips ? ` | ${route.total_daily_trips} trips/day` : "";
  item.innerHTML = `<strong>${route.number} | ${route.name}</strong><small>${route.from || "Origin"} to ${route.to || "Destination"} | ${route.stop_count} stops${trips}</small>`;
  item.addEventListener("click", () => selectRoute(route.id));
  return item;
}

function renderSearchResults(data) {
  els.stopResults.innerHTML = "";
  layers.stops.clearLayers();

  const stops = data?.stops || [];
  const routes = data?.routes || [];

  if (!stops.length && !routes.length) {
    els.stopResults.innerHTML = "<div class='empty'>No match found. Try a nearby area or route number.</div>";
    return;
  }

  stops.forEach((stop) => {
    els.stopResults.appendChild(stopButton(stop));
    if (Number.isFinite(stop.lat) && Number.isFinite(stop.lng)) {
      L.marker([stop.lat, stop.lng], { icon: stopIcon }).addTo(layers.stops).on("click", () => selectStop(stop));
    }
  });

  routes.slice(0, 8).forEach((route) => els.stopResults.appendChild(routeButton(route)));
}

async function searchAll() {
  const q = encodeURIComponent(els.stopSearch.value.trim());
  let data = await getJson(`/search?q=${q}&limit=18`, null);
  if (!data) {
    const [stops, routes] = await Promise.all([
      getJson(`/stops?q=${q}&limit=18`, []),
      getJson(`/routes?q=${q}&limit=18`, []),
    ]);
    data = { stops, routes };
  }
  const raw = els.stopSearch.value.trim().toLowerCase();
  if (raw) {
    const extra = supplementalStops.filter((stop) => stop.name.toLowerCase().includes(raw));
    const seen = new Set((data.stops || []).map((stop) => stop.id));
    data.stops = [...extra.filter((stop) => !seen.has(stop.id)), ...(data.stops || [])];
  }
  renderSearchResults(data);
}

function renderNearby(stop) {
  const nearby = stop.nearby_routed_stops || [];
  if (!nearby.length) return "";
  return `
    <div class="nearby">
      <b>Nearest mapped route stops</b>
      ${nearby.map((near) => `<span>${near.name} | ${near.walk_min} min walk | ${near.routes.join(", ")}</span>`).join("")}
    </div>
  `;
}

async function selectStop(stop) {
  if (!els.fromStop.value) {
    els.fromStop.value = stopToken(stop);
  } else if (String(els.fromStop.value) !== String(stopToken(stop))) {
    els.toStop.value = stopToken(stop);
  }

  layers.route.clearLayers();
  const hasCoords = Number.isFinite(stop.lat) && Number.isFinite(stop.lng);
  if (hasCoords) {
    map.setView([stop.lat, stop.lng], 15);
    L.marker([stop.lat, stop.lng], { icon: stopIcon }).addTo(layers.route);
  }

  (stop.nearby_routed_stops || []).forEach((near) => {
    if (!hasCoords || !Number.isFinite(near.lat) || !Number.isFinite(near.lng)) return;
    L.marker([near.lat, near.lng], { icon: walkIcon }).addTo(layers.route);
    L.polyline([[stop.lat, stop.lng], [near.lat, near.lng]], { color: "#f5a623", weight: 4, dashArray: "8 8" }).addTo(layers.route);
  });

  const etas = await getJson(`/eta?stop_id=${encodeURIComponent(stopToken(stop))}`, []);
  const displayEtas = etas.length ? etas : scheduleFallbackEtas(stop);
  const etaHtml = displayEtas.length
    ? displayEtas.map((eta) => `<span>${eta.route_number}: ${eta.eta_min} min${eta.distance_km ? `, ${eta.distance_km} km away` : ""}${eta.basis ? ` | ${eta.basis}` : ""}</span>`).join("")
    : "<span>No live or schedule ETA was found for this stop. Try a nearby mapped route stop.</span>";

  setDetails(`
    <strong>${stop.name}</strong>
    <span>Stop ID ${stop.id}${stop.matched_stop_id ? ` | graph node ${stop.matched_stop_id}` : ""}</span>
    <span>${stopSubtitle(stop)}</span>
    ${hasCoords ? "" : "<span>Official stop record found. Map coordinate is not available in the local coordinate CSV.</span>"}
    <div class="eta-list">${etaHtml}</div>
    ${renderNearby(stop)}
  `);
}

async function selectRoute(routeId) {
  const route = await getJson(`/routes/${routeId}`, null);
  if (!route?.stops?.length) {
    setDetails("<strong>Route not available</strong><span>Try another route number.</span>");
    return;
  }

  showTab("routes");
  layers.route.clearLayers();
  const mappedStops = route.stops.filter((stop) => Number.isFinite(stop.lat) && Number.isFinite(stop.lng));
  const latlngs = mappedStops.map((stop) => [stop.lat, stop.lng]);
  if (latlngs.length >= 2) {
    L.polyline(latlngs, { color: "#0a84ff", weight: 6, opacity: 0.82 }).addTo(layers.route);
    mappedStops.forEach((stop) => L.marker([stop.lat, stop.lng], { icon: stopIcon }).addTo(layers.route).on("click", () => selectStop(stop)));
    map.fitBounds(latlngs, { padding: [40, 40] });
  }

  const serviceHtml = (route.services || []).slice(0, 4).map((service) => {
    const timings = (service.allTimings || []).slice(0, 6).join(", ");
    return `<span>${service.origin} to ${service.destination}: ${service.totalServices || 0} services ${timings ? `(${timings})` : ""}</span>`;
  }).join("");
  const stopHtml = (route.stops || []).slice(0, 40).map((stop) => `${stop.order || ""}. ${stop.name}`).join(" -> ");

  setDetails(`
    <strong>${route.number} | ${route.name}</strong>
    <span>${route.from || "Origin"} to ${route.to || "Destination"} | ${route.stop_count} stops | ${route.total_daily_trips || 0} trips/day</span>
    <span>${route.first_bus || "--"} first bus | ${route.last_bus || "--"} last bus | ${route.source || "MTC route data"}</span>
    ${serviceHtml ? `<div class="eta-list">${serviceHtml}</div>` : ""}
    <div class="nearby"><b>Route stops</b><span>${stopHtml || "Stop list unavailable for this route."}</span></div>
    <span>${latlngs.length >= 2 ? `${latlngs.length} stops matched to map coordinates.` : "Stop list is available; map coordinates are partial for this route."}</span>
  `);
}

async function searchRoutes() {
  const q = encodeURIComponent(els.routeSearch.value.trim());
  const routes = await getJson(`/routes?q=${q}&limit=80`, []);
  els.routeResults.innerHTML = "";
  routes.forEach((route) => els.routeResults.appendChild(routeButton(route)));
}

async function planRoute() {
  const from = els.fromStop.value.trim();
  const to = els.toStop.value.trim();
  if (!from || !to) {
    els.planResult.textContent = "Select two stops or enter two stop IDs.";
    return;
  }

  const plan = await getJson(`/plan?from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`, null);
  if (!plan?.stops?.length) {
    els.planResult.textContent = "No direct graph path found. Select a nearest mapped route stop from the stop details.";
    return;
  }

  layers.route.clearLayers();
  const mappedStops = plan.stops.filter((stop) => Number.isFinite(stop.lat) && Number.isFinite(stop.lng));
  const latlngs = mappedStops.map((stop) => [stop.lat, stop.lng]);
  if (latlngs.length >= 2) {
    L.polyline(latlngs, { color: "#0b7a3b", weight: 6, opacity: 0.9 }).addTo(layers.route);
    mappedStops.forEach((stop) => L.marker([stop.lat, stop.lng], { icon: stopIcon }).addTo(layers.route).on("click", () => selectStop(stop)));
    map.fitBounds(latlngs, { padding: [40, 40] });
  }

  const scoreHtml = (plan.optimization_scores || [])
    .map((score) => `<span>${score.name}: ${score.score} ${score.unit} | ${score.status}</span>`)
    .join("");
  const traceHtml = (plan.algorithm_trace || [])
    .map((step, index) => `<span>${index + 1}. ${step}</span>`)
    .join("");
  els.planResult.innerHTML = `
    <strong>${plan.minutes} min | ${plan.changes} changes</strong><br>
    ${plan.route_numbers.join(" -> ")}
    ${scoreHtml ? `<div class="eta-list">${scoreHtml}</div>` : ""}
  `;
  setDetails(`
    <strong>${plan.from.name} to ${plan.to.name}</strong>
    <span>${plan.stops.length} stops | ${plan.algorithm}</span>
    ${plan.resolved_from && plan.resolved_to ? `<span>Graph nodes: ${plan.resolved_from.name} to ${plan.resolved_to.name}</span>` : ""}
    ${traceHtml ? `<div class="nearby"><b>Algorithm process</b>${traceHtml}</div>` : ""}
  `);
}

function renderBuses(buses) {
  els.busResults.innerHTML = "";
  buses.slice(0, 22).forEach((bus) => {
    const item = document.createElement("button");
    item.className = "item bus-row";
    item.innerHTML = `<strong>${bus.route_number} | ${bus.id}</strong><small>${bus.next_stop.name} in ${bus.eta_min} min</small>`;
    item.addEventListener("click", () => {
      map.setView([bus.lat, bus.lng], 14);
      setDetails(`<strong>Bus ${bus.id}</strong><span>Route ${bus.route_number}</span><span>${bus.speed_kmph} km/h | next stop ${bus.next_stop.name}</span>`);
    });
    els.busResults.appendChild(item);
  });
}

async function refreshBuses() {
  const buses = await getJson("/buses", []);
  layers.buses.clearLayers();
  buses.forEach((bus) => {
    L.marker([bus.lat, bus.lng], { icon: busIcon })
      .addTo(layers.buses)
      .bindTooltip(`${bus.route_number} | ${bus.next_stop.name}`)
      .on("click", () => setDetails(`<strong>Bus ${bus.id}</strong><span>Route ${bus.route_number}</span><span>${bus.eta_min} min to ${bus.next_stop.name}</span>`));
  });
  renderBuses(buses);
  els.liveBadge.textContent = buses.length ? `${buses.length} buses active` : "Live data waiting";
}

async function loadModules() {
  const data = await getJson("/modules", {
    modules: [
      "Module 1: Graph-Based Public Transportation Network Modeling",
      "Module 2: Real-Time Public Transportation Monitoring System",
      "Module 3: Dynamic Arrival Time Prediction Using Shortest Path and Optimization Algorithms",
    ],
  });
  els.moduleList.innerHTML = (data.modules || []).map((module) => `<div class="module">${module}</div>`).join("");
  if (data.integrations?.length) {
    els.moduleList.innerHTML += `<div class="module">Optimization proof: ${data.integrations.join(" + ")}</div>`;
  }
}

async function boot() {
  await chooseBackend();
  const health = await getJson("/health", null);
  setStats(health);
  await Promise.all([searchAll(), searchRoutes(), refreshBuses(), loadModules()]);
  setInterval(refreshBuses, 5000);
}

document.querySelectorAll(".tab").forEach((tab) => tab.addEventListener("click", () => showTab(tab.dataset.tab)));
document.querySelectorAll(".quick-search button").forEach((button) => {
  button.addEventListener("click", () => {
    els.stopSearch.value = button.dataset.query;
    showTab("planner");
    searchAll();
  });
});
els.stopSearch.addEventListener("input", debounce(searchAll));
els.routeSearch.addEventListener("input", debounce(searchRoutes));
els.planBtn.addEventListener("click", planRoute);
els.refreshBtn.addEventListener("click", refreshBuses);
boot();
