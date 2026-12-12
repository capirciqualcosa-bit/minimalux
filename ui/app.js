const svgCache = new Map();

async function getSvgMarkup(url) {
  if (svgCache.has(url)) return svgCache.get(url);
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const text = await res.text();
  svgCache.set(url, text);
  return text;
}

function applyLiveSvg(container, data) {
  const svg = container.querySelector("svg");
  if (!svg || !data) return;

  if (data.svg && typeof data.svg === "object") {
    for (const [selector, attrs] of Object.entries(data.svg)) {
      const el = svg.querySelector(selector);
      if (!el || !attrs) continue;
      for (const [attr, val] of Object.entries(attrs)) {
        el.setAttribute(attr, String(val));
      }
    }
    return;
  }

  // Fallback temporaneo per app non ancora migrate a data.svg
  const cpuPct = Math.max(0, Math.min(100, Number(data.cpu_pct) || 0));
  const memPct = Math.max(0, Math.min(100, Number(data.mem_pct) || 0));

  const maxH = 10;
  const bottomY = 15;

  const cpuEl = svg.querySelector("#sys-bar-cpu");
  const memEl = svg.querySelector("#sys-bar-ram");

  if (cpuEl) {
    const h = (cpuPct / 100) * maxH;
    cpuEl.style.transition = "y 0.4s ease, height 0.4s ease";
    cpuEl.setAttribute("height", h.toFixed(2));
    cpuEl.setAttribute("y", (bottomY - h).toFixed(2));
  }

  if (memEl) {
    const h = (memPct / 100) * maxH;
    memEl.style.transition = "y 0.4s ease, height 0.4s ease";
    memEl.setAttribute("height", h.toFixed(2));
    memEl.setAttribute("y", (bottomY - h).toFixed(2));
  }
}

async function updateLiveIcons() {
  const liveItems = document.querySelectorAll(".desktop-item[data-live='true']");
  for (const item of liveItems) {
    const appId = item.dataset.appId;
    const iconBox = item.querySelector(".desktop-icon");
    try {
      const res = await fetch(`/app/${appId}/api`, { cache: "no-store" });
      if (!res.ok) continue;
      const data = await res.json();
      applyLiveSvg(iconBox, data);
    } catch (_) {}
  }
}

async function launchApp(appId) {
  try {
    await fetch("/api/launch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ app: appId })
    });
  } catch (_) {}
}

async function renderApps(apps) {
  const grid = document.getElementById("apps-grid");
  grid.innerHTML = "";

  if (!apps.length) {
    grid.innerHTML = `<div class="empty-msg">Nessuna applicazione trovata in app/</div>`;
    return;
  }

  for (const app of apps) {
    const item = document.createElement("div");
    item.className = "desktop-item";
    item.dataset.appId = app.id;
    item.dataset.live = app.icon_behavior === "live" ? "true" : "false";

    const iconBox = document.createElement("div");
    iconBox.className = "desktop-icon";

    if (app.icon) {
      if (app.icon.endsWith(".svg") && app.icon_behavior === "live") {
        try {
          iconBox.innerHTML = await getSvgMarkup(app.icon);
        } catch (_) {
          iconBox.innerHTML = `<img src="${app.icon}" alt="${app.title}" />`;
        }
      } else {
        iconBox.innerHTML = `<img src="${app.icon}" alt="${app.title}" />`;
      }
    }

    const label = document.createElement("div");
    label.className = "desktop-label";
    label.textContent = app.title;

    item.appendChild(iconBox);
    item.appendChild(label);
    item.addEventListener("click", () => launchApp(app.id));

    grid.appendChild(item);
  }

  await updateLiveIcons();
}

async function loadDesktop() {
  try {
    const res = await fetch("/api/apps", { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    await renderApps(data.apps || []);
  } catch (_) {}
}

loadDesktop();
setInterval(updateLiveIcons, 2000);