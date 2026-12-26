(() => {
    let dataPromise, serial = 0, selectedNode;
    const load = () => dataPromise ||= fetch('/data/platform-support-v1.json').then(r => {
        if (!r.ok) throw Error('Matrix unavailable');
        return r.json();
    }).catch(e => { dataPromise = undefined; throw e; });
    const canonical = source => source ? `https://github.com/${source.repo}/blob/${source.sha}/${source.path}` : null;
    const anchor = (target, subject) => subject === 'platform' ? `target-${target}` :
        subject.startsWith('protocol:') ? `p-${target}-${subject.slice(9)}` :
        subject.startsWith('north:') ? `n-${target}-${subject.slice(6)}` : `c-${target}-${subject}`;
    const label = (matrix, status) => matrix.statuses.find(s => s.id === status)?.label || 'Unknown';
    const chip = (element, status, text) => {
        element.className = `support-badge is-${status}`;
        element.textContent = text;
    };
    const close = panel => {
        ++serial;
        panel.hidden = true;
        if (selectedNode?.isConnected) selectedNode.focus({ preventScroll: true });
    };
    async function select(node, updateUrl) {
        const panel = document.querySelector('.support-agent-panel');
        if (!panel) return;
        const $ = selector => panel.querySelector(selector);
        const target = node.dataset.agentTarget, subject = node.dataset.agentSubject;
        const link = new URL(subject.startsWith('protocol:') ? '/compatibility/protocols/' : '/compatibility/', location.origin);
        link.hash = anchor(target, subject);
        if (updateUrl && link.pathname === location.pathname) history.replaceState(history.state, '', link);
        const seq = ++serial;
        selectedNode = node;
        panel.hidden = false;
        const output = $('textarea'), status = $('[data-agent-status]'), copy = $('[data-agent-copy]');
        const raw = $('[data-agent-raw]'), heading = $('#support-task-title');
        raw.open = false;
        $('.support-agent-body').scrollTop = 0;
        copy.disabled = true;
        output.value = link.href;
        heading.textContent = 'Task details';
        $('[data-agent-breadcrumb]').textContent = 'Selected engineering task';
        $('[data-agent-summary]').textContent = 'Loading selected task…';
        for (const key of ['next', 'checks', 'priority']) $(`[data-agent-${key}]`).textContent = '';
        $('[data-agent-profiles]').hidden = true;
        $('[data-agent-profile-list]').replaceChildren();
        for (const selector of ['[data-agent-evidence]', '[data-agent-pr]', '[data-agent-target-link]']) $(selector).removeAttribute('href');
        chip($('[data-agent-proof]'), 'unknown', 'North Star proof: Not yet recorded');
        chip($('[data-agent-reviewed]'), 'unknown', 'Reviewed PR evidence: Unknown');
        status.textContent = 'Loading selected task…';
        if (updateUrl) heading.focus({ preventScroll: true });
        try {
            const { historical: m, north_star: ns } = await load();
            if (seq !== serial || !panel.isConnected) return;
            const work = m.work[target], profile = ns.policy.profiles[target];
            const displayName = m.targets.find(t => t.id === target)?.label || target;
            const protocol = subject.startsWith('protocol:') ? m.protocols.find(p => p.id === subject.slice(9)) : null;
            const gate = subject.startsWith('north:') ? subject.slice(6) : subject;
            const gateTitle = m.gates.find(g => g.id === gate)?.label || gate.replaceAll('_', ' ');
            const ledgerSubject = protocol ? subject : subject.startsWith('north:') ? gate : ({
                contract:'contract',host:'native_host_build',package:'product_build',launch:'launch',
                interaction:'native_interaction',frame:'real_client_pixels',shm:'graphics_cpu',gpu:'graphics_gpu',
                gl:'graphics_gpu',vulkan:'graphics_gpu',xdg:'protocol_behavior',deco:'native_window_lifecycle',
                seat:'input_and_accessibility',clipboard:'protocol_behavior',ime:'input_and_accessibility',
                dnd:'protocol_behavior',transport:'protocol_behavior',gtk:'real_client_pixels'
            }[subject] || subject);
            const records = ns.claims[target]?.[ledgerSubject] || [];
            const platformRecords = Object.values(ns.claims[target] || {}).flat();
            const platformClaims = Object.entries(m.claims[target] || {});
            const historical = protocol ? m.protocol_claims[target]?.[protocol.id] || m.protocol_defaults[target] : m.claims[target]?.[gate];
            const source = m.sources[historical?.source || work.source];
            const reviewSummary = subject === 'platform' && platformClaims.length ? platformClaims.map(([id, claim]) =>
                `${id}: ${claim.status}: ${claim.note}; ${canonical(m.sources[claim.source])}`).join('\n') :
                historical ? historical.status + ': ' + historical.note : 'unknown';
            const displayedRecords = subject === 'platform' ? platformRecords : records;
            const check = protocol ?
                `Prove ${protocol.id} v${protocol.version} on an actual device using native or adapted semantics; otherwise test correct unavailability. Record advertised version, behavior and artifact hash.` :
                `Prove ${subject === 'platform' ? 'the next action' : ledgerSubject.replaceAll('_', ' ')} on an actual device. Record device profile, pinned commits, test command, expected and observed results, exit status, and artifact hash.`;
            const hostProfiles = profile.host_profiles || [];
            const hostLabel = host => ({ios:"iPhone",ipados:"iPad",android:"Android",macos:"macOS",windows:"Windows",linux:"Linux",web:"Browser"}[host] || host);
            const hostDetails = host => `${hostLabel(host.host)}: ${host.mode}. ${host.constraints}${host.host === "ipados" ? " Use an external pointer and keyboard where supported." : ""}`;
            const comparison = hostProfiles.length ? [
                `Host comparison, capability guidance only (not Wawona proof): current manifest adapter field ${m.targets.find(t => t.id === target)?.exact_host || 'unknown'}, not a host support claim.`,
                ...hostProfiles.map(h => `${hostDetails(h)} ${h.source || ''}`)
            ] : [];
            const lines = [
                `Wawona engineering task: ${target} / ${subject}`,
                `Deep link: ${link.href}`,
                `North Star: https://github.com/Wawona/Wawona/blob/${ns.commit}/NORTH_STAR.md`,
                `Target profile design: ${profile.native_ui}; ${profile.windows}; ${profile.input}; ${profile.constraints}`,
                protocol ? `Shared catalog: ${protocol.catalog} v${protocol.version}; implementation https://github.com/Wawona/Wawona/blob/${m.scope_sha}/${protocol.path}` : `Gate: ${ledgerSubject}`,
                `North Star mapping/proof: ${displayedRecords.length ? displayedRecords.map(r => `${r.subject}, ${r.profile}: ${r.mapping || 'not a protocol mapping'} / ${r.status} (${r.note}) ${r.source_url || ''}`).join('; ') : 'unknown; no device-specific ledger record'}`,
                `Reviewed PR evidence (not North Star proof): ${reviewSummary}`,
                `Evidence: ${canonical(source)}; PR https://github.com/${source.repo}/pull/${source.pr}`,
                `${work.priority} target next action: ${work.next}`,
                `Scoped check: ${check} Avoid unsupported claims.`,
                ...comparison,
                ...(profile.sources || []).map(url => `Platform guidance: ${url}`),
                `Machine-readable evidence: ${location.origin}/data/platform-support-v1.json`
            ];
            output.value = lines.join('\n');
            $('[data-agent-breadcrumb]').textContent = `${displayName} · ${protocol ? 'Wayland protocol' : subject.startsWith('north:') ? 'North Star gate' : 'Engineering task'}`;
            heading.textContent = protocol ? protocol.id : subject === 'platform' ? `${displayName} next steps` : gateTitle;
            chip($('[data-agent-proof]'), 'unknown', displayedRecords.length ?
                `North Star proof: ${displayedRecords.length} scoped record(s)` : 'North Star proof: Not yet recorded');
            if (subject === 'platform' && platformClaims.length) {
                chip($('[data-agent-reviewed]'), 'unknown', `Reviewed PR evidence: ${platformClaims.length} checks`);
                const priorityClaims = platformClaims.filter(([, c]) => ['partial', 'blocked'].includes(c.status));
                const chosen = priorityClaims.length ? priorityClaims.slice(0, 2) : platformClaims.slice(0, 2);
                $('[data-agent-summary]').textContent = chosen.map(([id, c]) =>
                    `${m.gates.find(g => g.id === id)?.label || id} (${label(m, c.status)}): ${c.note}`).join(' ');
            } else {
                chip($('[data-agent-reviewed]'), historical?.status || 'unknown',
                    `Reviewed PR evidence: ${label(m, historical?.status)}`);
                $('[data-agent-summary]').textContent = historical?.note || 'No reviewed result for this check in the current snapshot.';
            }
            if (protocol) $('[data-agent-summary]').textContent += ` Shared catalog: ${protocol.catalog} v${protocol.version}. Registry classification is not device proof.`;
            $('[data-agent-priority]').textContent = work.priority;
            $('[data-agent-next]').textContent = work.next;
            $('[data-agent-checks]').textContent = check;
            $('[data-agent-evidence]').href = canonical(source);
            $('[data-agent-pr]').href = `https://github.com/${source.repo}/pull/${source.pr}`;
            $('[data-agent-target-link]').href = `/compatibility/#target-${target}`;
            if (hostProfiles.length || profile.sources?.length) {
                $('[data-agent-profiles]').hidden = false;
                $('[data-agent-profiles] summary').textContent = hostProfiles.length ? 'Compare host display capabilities' : 'Platform design guidance';
                const list = $('[data-agent-profile-list]');
                for (const host of hostProfiles) {
                    const item = document.createElement('li');
                    item.textContent = hostDetails(host) + " ";
                    if (host.source) {
                        const a = document.createElement('a'); a.href = host.source; a.textContent = 'Platform docs'; item.append(a);
                    }
                    list.append(item);
                }
                for (const [i, url] of (profile.sources || []).entries()) {
                    const item = document.createElement('li'), a = document.createElement('a');
                    a.href = url; a.textContent = `Platform guide ${i + 1}`; item.append(a); list.append(item);
                }
            }
            copy.disabled = false;
            status.textContent = 'Task ready.';
        } catch {
            raw.open = true;
            status.textContent = 'Matrix unavailable. Select and copy the deep link manually.';
        }
    }
    function openStageLink() {
        const target = document.getElementById(location.hash.slice(1));
        if (target?.matches('.support-stage')) {
            target.open = true;
        }
    }
    document.addEventListener('click', async event => {
        const summary = event.target.closest?.('[data-stage-summary]');
        if (summary) {
            const stage = summary.closest('.support-stage');
            if (!stage.open && location.hash !== '#' + stage.id) {
                history.pushState(history.state, '', '#' + stage.id);
            }
            return;
        }
        const button = event.target.closest?.('[data-stage-copy]');
        if (!button) return;
        const card = button.closest('.support-stage');
        const status = card.querySelector('[data-stage-status]');
        const output = card.querySelector('[data-stage-payload]');
        button.disabled = true;
        try {
            const { north_star: ns, historical: historical, north_star_stages: mapping } = await load();
            const stage = mapping.stages.find(row => row.id === card.dataset.stage);
            if (!stage || !card.isConnected) return;
            const evidence = stage.gates.map(gate => ({
                gate,
                link: location.origin + '/compatibility/#north-gate-' + gate,
                profiles: Object.entries(ns.claims).flatMap(([target, claims]) =>
                    (claims[gate] || []).map(record => ({target, ...record})))
            }));
            const task = {schema: 1, stage: stage.id, title: stage.title, next: stage.next,
                verify: stage.check, policy_commit: ns.commit, historical_as_of: historical.as_of,
                deep_link: location.origin + stage.anchor, gates: evidence,
                unmapped_metrics: stage.unmapped_metrics,
                proof: {records: stage.records, verified: stage.verified_records, unavailable: stage.unavailable_records},
                release_profiles: ns.release_targets.length,
                branch_observation: location.origin + '/data/branches-v1.json',
                note: 'No completion or release claim. Historical PR evidence and branch observations are separate from canonical profile proof.'};
            const text = [`Wawona engineering stage: ${stage.title}`,
                `Deep link: ${task.deep_link}`, `North Star: https://github.com/Wawona/Wawona/blob/${ns.commit}/NORTH_STAR.md`,
                `Next task: ${stage.next}`, `Verify: ${stage.check}`,
                `Formal ledger: ${stage.records} scoped records; ${stage.verified_records} verified; ${stage.unavailable_records} proved unavailable.`,
                ...evidence.map(g => `${g.gate}: ${g.profiles.length} scoped records; ${g.link}`),
                `Not mapped/measured: ${stage.unmapped_metrics.join('; ') || 'None additionally specified'}`,
                `Historical snapshot: ${historical.as_of}`, `Branch observation: ${task.branch_observation}`, task.note].join('\n');
            output.value = button.dataset.stageCopy === 'json' ? JSON.stringify(task, null, 2) : text;
            try {
                await navigator.clipboard.writeText(output.value);
                output.hidden = true;
                status.textContent = 'Task copied.';
            } catch {
                output.hidden = false; output.focus(); output.select();
                status.textContent = 'Select and copy the task.';
            }
        } catch {
            status.textContent = 'Task data unavailable. Use the visible task or download Agent JSON.';
        } finally { button.disabled = false; }
    });
    window.addEventListener('hashchange', openStageLink);
    window.addEventListener('popstate', openStageLink);
    document.addEventListener('DOMContentLoaded', openStageLink);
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
        if (node.hasAttribute('data-agent-close')) { close(panel); return; }
        const output = panel.querySelector('textarea'), status = panel.querySelector('[data-agent-status]');
        try {
            await navigator.clipboard.writeText(output.value);
            status.textContent = 'Task copied.';
        } catch {
            panel.querySelector('[data-agent-raw]').open = true;
            output.focus(); output.select();
            status.textContent = 'Select and copy the task.';
        }
    }, true);
    document.addEventListener('keydown', event => {
        const panel = document.querySelector('.support-agent-panel:not([hidden])');
        if (event.key === 'Escape' && panel) { event.preventDefault(); close(panel); }
    });
    function selectDeepLink() {
        const target = document.getElementById(location.hash.slice(1));
        if (!target) return;
        let node = target.matches('[data-agent-select]') ? target : target.querySelector('[data-agent-select]');
        if (!node && location.hash.startsWith('#target-')) node = document.getElementById('tile-' + location.hash.slice(8));
        if (node) select(node, false);
    }
    window.addEventListener('hashchange', selectDeepLink);
    document.addEventListener('DOMContentLoaded', selectDeepLink);
})();
