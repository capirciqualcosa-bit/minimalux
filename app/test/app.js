async function refreshStats() {
  try {
    const res = await fetch("/app/test/api", { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    document.getElementById("hostname").textContent = data.hostname ?? "-";
    document.getElementById("kernel").textContent = data.kernel ?? "-";
    document.getElementById("uptime").textContent = data.uptime ?? "-";
    document.getElementById("load").textContent = data.load ?? "-";
    document.getElementById("memory").textContent = data.memory ?? "-";
  } catch (_) {
    // Ignora errori temporanei durante l'avvio
  }
}

document.getElementById("btn-close").addEventListener("click", async () => {
  try {
    await fetch("/api/close", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ app: "test" })
    });
  } catch (_) {}
  window.close();
});

refreshStats();
setInterval(refreshStats, 2000);