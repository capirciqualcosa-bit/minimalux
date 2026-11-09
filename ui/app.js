let openApps = [];

async function initDesktop() {
    try {
        const res = await fetch('/api/apps');
        const apps = await res.json();
        
        const container = document.getElementById('app-icons-container');
        if (!container) return;
        container.innerHTML = '';

        for (const app of apps) {
            const icon = document.createElement('div');
            icon.className = 'app-icon';
            
            // Carichiamo l'icona SVG se definita nel manifest
            let iconHtml = `<div class="icon-placeholder">📦</div>`;
            if (app.icon) {
                try {
                    const iconRes = await fetch(`/app/${app.id}/${app.icon}`);
                    if (iconRes.ok) {
                        const svgText = await iconRes.text();
                        iconHtml = `<div class="icon-svg-container">${svgText}</div>`;
                    }
                } catch (e) {
                    console.error("Errore caricamento icona SVG per", app.id);
                }
            }

            icon.innerHTML = `
                ${iconHtml}
                <div class="icon-title">${app.title}</div>
            `;
            
            icon.addEventListener('pointerdown', (e) => {
                e.preventDefault();
                toggleApp(app);
            });

            container.appendChild(icon);
        }
    } catch (e) {
        console.error("Errore caricamento app desktop:", e);
    }
}

function toggleApp(app) {
    const stack = document.getElementById('app-stack');
    if (!stack) return;

    const existingIndex = openApps.findIndex(item => item.id === app.id);

    if (existingIndex > -1) {
        openApps.splice(existingIndex, 1);
    } else {
        openApps.push(app);
    }

    renderAppStack();
}

function renderAppStack() {
    const stack = document.getElementById('app-stack');
    if (!stack) return;
    
    stack.innerHTML = '';

    if (openApps.length === 0) {
        stack.innerHTML = `
            <div class="welcome-screen">
                <div class="welcome-title">WORKSPACE LIBERO</div>
                <div class="welcome-subtitle">Seleziona un'app dal desktop a sinistra per aprirla.</div>
            </div>
        `;
        return;
    }

    openApps.forEach((app, index) => {
        const win = document.createElement('div');
        const isActive = index === openApps.length - 1;
        win.className = `app-window ${isActive ? 'active' : ''}`;
        
        win.innerHTML = `
            <div class="app-header">
                <span>${app.title}</span>
                <span class="app-close-btn" data-appid="${app.id}">[ESC / X]</span>
            </div>
            <iframe class="app-iframe" src="${app.route}"></iframe>
        `;
        
        const closeBtn = win.querySelector('.app-close-btn');
        closeBtn.addEventListener('pointerdown', (e) => {
            e.preventDefault();
            toggleApp(app);
        });

        stack.appendChild(win);
    });
}

// Scorciatoie da tastiera globali (ESC per chiudere l'app in cima)
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' || (e.ctrlKey && e.key === 'Escape')) {
        e.preventDefault();
        if (openApps.length > 0) {
            openApps.pop();
            renderAppStack();
        }
    }
});

// Avvio
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initDesktop);
} else {
    initDesktop();
}