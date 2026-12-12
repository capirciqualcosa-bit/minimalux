console.log("=== APP.JS DI CLOCK CARICATO ===");

// 1. Chiusura finestra da pulsante nella titlebar
(function initCloseButton() {
    const closeBtn = document.getElementById('btn-close');
    if (!closeBtn) return;

    closeBtn.addEventListener('click', async () => {
        try {
            await fetch('/api/close', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ app: 'clock' })
            });
        } catch (_) {}

        try {
            window.close();
        } catch (_) {}
    });
})();

// 2. Schermata principale dell'applicazione (Orologio digitale + Calendario)
(function initClockWindow() {
    const timeEl = document.getElementById('digital-time');
    const dateEl = document.getElementById('digital-date');
    const calGridEl = document.getElementById('calendar-grid');

    if (!timeEl || !calGridEl) return;

    function renderCalendar(date) {
        calGridEl.innerHTML = '';

        const year = date.getFullYear();
        const month = date.getMonth();

        const daysOfWeek = ['L', 'M', 'M', 'G', 'V', 'S', 'D'];
        daysOfWeek.forEach(d => {
            const header = document.createElement('div');
            header.className = 'cal-header';
            header.textContent = d;
            calGridEl.appendChild(header);
        });

        const firstDayIndex = (new Date(year, month, 1).getDay() + 6) % 7;
        const totalDays = new Date(year, month + 1, 0).getDate();
        const today = date.getDate();
        const isCurrentMonth = (new Date().getMonth() === month && new Date().getFullYear() === year);

        for (let i = 0; i < firstDayIndex; i++) {
            const emptyCell = document.createElement('div');
            emptyCell.className = 'cal-day empty';
            calGridEl.appendChild(emptyCell);
        }

        for (let day = 1; day <= totalDays; day++) {
            const dayCell = document.createElement('div');
            dayCell.className = 'cal-day';
            dayCell.textContent = day;

            if (isCurrentMonth && day === today) {
                dayCell.classList.add('today');
            }

            calGridEl.appendChild(dayCell);
        }
    }

    function updateAppView() {
        const now = new Date();
        timeEl.textContent = now.toLocaleTimeString('it-IT');
        const options = { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' };
        dateEl.textContent = now.toLocaleDateString('it-IT', options).toUpperCase();
    }

    const initialDate = new Date();
    renderCalendar(initialDate);
    updateAppView();

    setInterval(updateAppView, 1000);
})();