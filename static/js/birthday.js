let sheet, balloons, toggle, hat, paused = false, activeYear;
export function syncBirthday(active, year) {
    if (active && !sheet) {
        activeYear = year;
        try { paused = sessionStorage.getItem('wawonaBirthdayPaused') === String(year); } catch {}
        sheet = document.createElement('link');
        sheet.rel = 'stylesheet';
        sheet.href = '/css/birthday.css';
        const loading = sheet;
        loading.onload = () => {
            if (sheet !== loading) return;
            hat = document.createElement('i');
            hat.id = 'birthday-hat';
            hat.setAttribute('aria-hidden', 'true');
            document.querySelector('.site-nav .logo')?.append(hat);
            balloons = document.createElement('div');
            balloons.id = 'birthday-balloons';
            balloons.setAttribute('aria-hidden', 'true');
            for (let i = 0; i < 6; i++) balloons.append(document.createElement('i'));
            toggle = document.createElement('button');
            toggle.id = 'birthday-toggle';
            toggle.type = 'button';
            toggle.setAttribute('aria-label', 'Pause birthday balloons');
            toggle.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><ellipse cx="12" cy="8" rx="6" ry="7"/><path d="M12 15l-2 3h4l-2-3m0 3c-4 2 4 2 0 5"/></svg>';
            toggle.onclick = () => {
                paused = !paused;
                try { sessionStorage.setItem('wawonaBirthdayPaused', paused ? String(activeYear) : ''); } catch {}
                syncBirthday(true, activeYear);
            };
            document.body.append(balloons, toggle);
            syncBirthday(true, year);
        };
        loading.onerror = () => { if (sheet === loading) { loading.remove(); sheet = null; } };
        document.head.append(sheet);
    } else if (!active && sheet) {
        sheet.remove();
        balloons?.remove();
        toggle?.remove();
        hat?.remove();
        sheet = balloons = toggle = hat = null;
    }
    if (balloons) {
        balloons.hidden = paused || document.hidden;
        toggle.setAttribute('aria-pressed', String(paused));
        toggle.title = paused ? 'Resume birthday balloons' : 'Pause birthday balloons';
    }
}
