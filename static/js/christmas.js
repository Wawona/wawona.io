let style, snow, toggle, bow, paused = false;
export function syncChristmas(christmas, year) {
    if (christmas && !style) {
        try { paused = sessionStorage.getItem('wawonaChristmasPaused') === String(year); } catch {}
        style = document.createElement('link');
        style.rel = 'stylesheet';
        style.href = '/css/christmas.css';
        // Don't show unstyled decoration if the date changes or loading fails.
        const sheet = style;
        style.onload = () => {
            const now = new Date();
            if (style !== sheet || now.getMonth() !== 11 || now.getDate() !== 25) return;
            bow = document.createElement('i');
            bow.id = 'christmas-bow';
            bow.setAttribute('aria-hidden', 'true');
            document.querySelector('.site-nav .logo')?.append(bow);
            snow = document.createElement('div');
            snow.id = 'christmas-snow';
            snow.setAttribute('aria-hidden', 'true');
            toggle = document.createElement('button');
            toggle.id = 'christmas-snow-toggle';
            toggle.type = 'button';
            toggle.setAttribute('aria-label', 'Pause snowfall');
            toggle.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M12 2v20M3.34 7l17.32 10m0-10L3.34 17M9 5l3 3 3-3m-6 14 3-3 3 3M4 10l4-1-1-4m10 14-1-4 4-1M7 19l1-4-4-1m16-4-4-1 1-4"/></svg>';
            toggle.onclick = () => {
                paused = !paused;
                try { sessionStorage.setItem('wawonaChristmasPaused', paused ? String(new Date().getFullYear()) : ''); } catch {}
                const date = new Date();
                syncChristmas(date.getMonth() === 11 && date.getDate() === 25, date.getFullYear());
            };
            document.body.append(snow, toggle);
            syncChristmas(true, year);
        };
        document.head.append(style);
    } else if (!christmas && style) {
        style.remove();
        snow?.remove();
        toggle?.remove();
        bow?.remove();
        style = snow = toggle = bow = null;
    }
    if (snow) {
        snow.hidden = paused || document.hidden;
        toggle.setAttribute('aria-pressed', String(paused));
        toggle.title = paused ? 'Resume snowfall' : 'Pause snowfall';
    }
}
