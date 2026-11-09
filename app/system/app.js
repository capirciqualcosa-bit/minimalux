async function fetchMetrics() {
    try {
        const res = await fetch('./api');
        const data = await res.json();
        document.getElementById('val-temp').innerText = `${data.temp} °C`;
        document.getElementById('val-ram').innerText = `${data.ram} %`;
        document.getElementById('val-disk').innerText = `${data.disk} %`;
        document.getElementById('val-cpu').innerText = `${data.cpu} %`;
    } catch (e) {
        console.error("Errore fetch metriche system:", e);
    }
}

setInterval(fetchMetrics, 2000);
fetchMetrics();