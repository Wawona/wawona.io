(() => {
    let dataPromise;
    const load = () => dataPromise ||= fetch('/data/platform-support-v1.json').then(r => {
        if (!r.ok) throw Error('Matrix unavailable');
        return r.json();
    }).catch(e => { dataPromise = undefined; throw e; });
    const canonical = (matrix, source) => source ? `https://github.com/${source.repo}/blob/${source.sha}/${source.path}` : null;
    const anchor = (target, subject) => subject === 'platform' ? `target-${target}` :
        subject.startsWith('protocol:') ? `p-${target}-${subject.slice(9)}` :
        subject.startsWith('north:') ? `n-${target}-${subject.slice(6)}` : `c-${target}-${subject}`;
    let serial = 0;
    async function select(node, updateUrl) {
        const panel = document.querySelector('.support-agent-panel');
        if (!panel) return;
        const target = node.dataset.agentTarget, subject = node.dataset.agentSubject;
        const link = new URL(subject.startsWith('protocol:') ? '/support/protocols/' : '/support/', location.origin);
        link.hash = anchor(target, subject);
        if (updateUrl && link.pathname === location.pathname) history.replaceState(history.state, '', link);
        const seq = ++serial;
        panel.hidden = false;
        const output = panel.querySelector('textarea'), status = panel.querySelector('[data-agent-status]');
        output.value = link.href;
        status.textContent = 'Loading selected task…';
        try {
            const { historical: m, north_star: ns } = await load();
            if (seq !== serial || !panel.isConnected) return;
            const work = m.work[target], profile = ns.policy.profiles[target];
            const protocol = subject.startsWith('protocol:') ? m.protocols.find(p => p.id === subject.slice(9)) : null;
            const gate = subject.startsWith('north:') ? subject.slice(6) : subject;
            const ledgerSubject = protocol ? subject : subject.startsWith('north:') ? gate : ({
                contract:'contract',host:'native_host_build',package:'product_build',launch:'launch',
                interaction:'native_interaction',frame:'real_client_pixels',shm:'graphics_cpu',gpu:'graphics_gpu',
                gl:'graphics_gpu',vulkan:'graphics_gpu',xdg:'protocol_behavior',deco:'native_window_lifecycle',
                seat:'input_and_accessibility',clipboard:'protocol_behavior',ime:'input_and_accessibility',
                dnd:'protocol_behavior',transport:'protocol_behavior',gtk:'real_client_pixels'
            }[subject] || subject);
            const records = ns.claims[target]?.[ledgerSubject] || [];
            const historical = protocol ? m.protocol_claims[target]?.[protocol.id] || m.protocol_defaults[target] :
                m.claims[target]?.[gate];
            const source = m.sources[historical?.source || work.source];
            const lines = [
                `Wawona engineering task: ${target} / ${subject}`,
                `Deep link: ${link.href}`,
                `North Star: https://github.com/Wawona/Wawona/blob/${ns.commit}/NORTH_STAR.md`,
                `Target profile design: ${profile.native_ui}; ${profile.windows}; ${profile.input}; ${profile.constraints}`,
                protocol ? `Shared catalog: ${protocol.catalog} v${protocol.version}; implementation https://github.com/Wawona/Wawona/blob/${m.scope_sha}/${protocol.path}` : `Gate: ${ledgerSubject}`,
                `North Star mapping/proof: ${records.length ? records.map(r => `${r.profile}: ${r.mapping || 'not a protocol mapping'} / ${r.status} (${r.note}) ${r.source_url || ''}`).join('; ') : 'unknown; no device-specific ledger record'}`,
                `Historical observation (not North Star proof): ${historical ? historical.status + ' — ' + historical.note : 'unknown'}`,
                `Evidence: ${canonical(m, source)}; PR https://github.com/${source.repo}/pull/${source.pr}`,
                `${work.priority} target next action: ${work.next}`,
                protocol ? `Scoped check: implement or prove ${protocol.id} v${protocol.version} on this device via native/adapted semantics; otherwise verify unavailable/negative test. Record advertisement, behavior, and artifact hash; do not infer from registry.` : `Scoped check: prove ${ledgerSubject} with actual target/profile, pinned commits, command, expected/observed result, exit status, and artifact hash. Avoid unsupported claims.`,
                `Machine-readable evidence: ${location.origin}/data/platform-support-v1.json`
            ];
            output.value = lines.join('\n');
            panel.querySelector('[data-agent-evidence]').href = canonical(m, source);
            panel.querySelector('[data-agent-target-link]').href = `/support/#target-${target}`;
            status.textContent = 'Task ready.';
        } catch (error) {
            status.textContent = 'Matrix unavailable. Select and copy the deep link manually.';
        }
    }
    document.addEventListener('click', async event => {
        const node = event.target.closest?.('[data-agent-select], [data-agent-copy], [data-agent-close]');
        if (!node) return;
        if (node.hasAttribute('data-agent-select')) {
            if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
            event.preventDefault();
            event.stopPropagation();
            select(node, true);
            return;
        }
        const panel = node.closest('.support-agent-panel');
        if (!panel) return;
        if (node.hasAttribute('data-agent-close')) { ++serial; panel.hidden = true; return; }
        const output = panel.querySelector('textarea'), status = panel.querySelector('[data-agent-status]');
        try {
            await navigator.clipboard.writeText(output.value);
            status.textContent = 'Task copied.';
        } catch {
            output.focus(); output.select();
            status.textContent = 'Select and copy the task.';
        }
    }, true);
    function selectDeepLink() {
        let target = document.getElementById(location.hash.slice(1));
        if (!target) return;
        let node = target.matches('[data-agent-select]') ? target : target.querySelector('[data-agent-select]');
        if (!node && location.hash.startsWith('#target-')) node = document.getElementById('tile-' + location.hash.slice(8));
        if (node) select(node, false);
    }
    window.addEventListener('hashchange', selectDeepLink);
    document.addEventListener('DOMContentLoaded', selectDeepLink);
})();
