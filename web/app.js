/**
 * Council Web Client — WebSocket event handler + DOM renderer.
 */

const arena = document.getElementById('arena');
const input = document.getElementById('questionInput');
const submitBtn = document.getElementById('submitBtn');
const deepMode = document.getElementById('deepMode');
const statusDot = document.querySelector('.status-dot');
const statusText = document.querySelector('.status-text');

let ws = null;
let running = false;

// ===== WebSocket Connection =====

function connect() {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${protocol}//${location.host}/ws`);

    ws.onopen = () => {
        statusDot.className = 'status-dot connected';
        statusText.textContent = 'Connected';
        submitBtn.disabled = false;
    };

    ws.onmessage = (e) => {
        const event = JSON.parse(e.data);
        handleEvent(event);
    };

    ws.onclose = () => {
        statusDot.className = 'status-dot';
        statusText.textContent = 'Disconnected';
        submitBtn.disabled = true;
        running = false;
        setTimeout(connect, 3000);
    };

    ws.onerror = () => {
        statusDot.className = 'status-dot error';
        statusText.textContent = 'Error';
    };
}

// ===== Submit Question =====

function submit() {
    const question = input.value.trim();
    if (!question || running || !ws) return;

    running = true;
    submitBtn.disabled = true;
    input.disabled = true;
    arena.innerHTML = '';

    ws.send(JSON.stringify({
        question: question,
        generations: deepMode.checked ? 3 : 2
    }));
}

submitBtn.addEventListener('click', submit);
input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') submit();
});

// ===== Event Handlers =====

function handleEvent(event) {
    const handlers = {
        phase: renderPhase,
        agent_start: renderAgentStart,
        agent_done: renderAgentDone,
        agent_stream: renderAgentStream,
        all_responses: renderAllResponses,
        info: renderInfo,
        diversity: renderDiversity,
        similarity_matrix: renderMatrix,
        redundant_pairs: renderRedundant,
        clusters: renderClusters,
        eval_start: renderEvalStart,
        eval_done: renderEvalDone,
        evaluator_weights: renderWeights,
        standings: renderStandings,
        elimination: renderElimination,
        mutation: renderMutation,
        synthesis_start: renderSynthesisStart,
        final_answer: renderFinalAnswer,
        error: renderError,
        done: onDone,
    };

    const handler = handlers[event.type];
    if (handler) handler(event);
}

// ===== Renderers =====

function renderPhase(e) {
    const card = el('div', 'event-card phase-card');
    card.innerHTML = `
        <div class="phase-title">PHASE ${e.phase}: ${e.name}</div>
        ${e.gen ? `<div class="phase-gen">Generation ${e.gen} / ${e.total_gens}</div>` : ''}
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderAgentStart(e) {
    const card = el('div', 'event-card agent-card thinking');
    card.id = `agent-${e.name}`;
    card.innerHTML = `
        <span class="agent-emoji">${e.emoji}</span>
        <div class="agent-info">
            <div class="agent-name">${e.name}</div>
            <div class="agent-status">thinking<span class="spinner"></span></div>
        </div>
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderAgentStream(e) {
    const card = document.getElementById(`agent-${e.name}`);
    if (!card) return;
    const status = card.querySelector('.agent-status');
    if (status) {
        const snippet = e.snippet.length > 80 ? e.snippet.slice(0, 80) + '...' : e.snippet;
        status.innerHTML = `<span style="color: var(--text-dim); font-style: normal">${escapeHtml(snippet)}</span><span class="spinner"></span>`;
    }
}

function renderAgentDone(e) {
    const card = document.getElementById(`agent-${e.name}`);
    if (!card) return;
    card.classList.remove('thinking');
    const info = card.querySelector('.agent-info');
    if (info) {
        const snippet = e.response.length > 150 ? e.response.slice(0, 150) + '...' : e.response;
        info.innerHTML = `
            <div class="agent-name">✅ ${e.name}</div>
            <div class="agent-response">${escapeHtml(snippet)}</div>
        `;
    }
}

function renderAllResponses(e) {
    // Responses already shown via agent_done, skip duplicate
}

function renderInfo(e) {
    const card = el('div', 'event-card info-card');
    card.textContent = e.message;
    arena.appendChild(card);
    scrollToBottom();
}

function renderDiversity(e) {
    const score = e.score;
    let level, label;
    if (score >= 0.7) { level = 'high'; label = 'Healthy diversity'; }
    else if (score >= 0.4) { level = 'medium'; label = 'Moderate diversity'; }
    else { level = 'low'; label = '⚠️ Low diversity — groupthink risk'; }

    const card = el('div', 'event-card diversity-card');
    card.innerHTML = `
        <span style="font-size:1.1rem">📊</span>
        <div style="flex:1">
            <div style="font-size:0.78rem; color:var(--text-dim); margin-bottom:4px">Diversity Score — ${label}</div>
            <div class="diversity-bar">
                <div class="diversity-fill ${level}" style="width:${score * 100}%"></div>
            </div>
        </div>
        <span class="diversity-value" style="color:var(--accent-${level === 'high' ? 'green' : level === 'medium' ? 'orange' : 'red'})">${score.toFixed(2)}</span>
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderMatrix(e) {
    const { names, matrix } = e;
    let html = '<table class="matrix-table"><tr><th></th>';
    names.forEach(n => html += `<th>${n.slice(0, 6)}</th>`);
    html += '</tr>';

    for (let i = 0; i < names.length; i++) {
        html += `<tr><th>${names[i].slice(0, 8)}</th>`;
        for (let j = 0; j < names.length; j++) {
            const v = matrix[i][j];
            let cls = 'matrix-cell-low';
            if (i === j) cls = 'matrix-cell-self';
            else if (v > 0.92) cls = 'matrix-cell-high';
            else if (v > 0.8) cls = 'matrix-cell-med';
            const display = i === j ? '—' : v.toFixed(2);
            html += `<td class="${cls}">${display}</td>`;
        }
        html += '</tr>';
    }
    html += '</table>';

    const card = el('div', 'event-card');
    card.innerHTML = `<div style="font-size:0.78rem; color:var(--text-dim); margin-bottom:8px; font-weight:600">🔗 SIMILARITY MATRIX</div>${html}`;
    arena.appendChild(card);
    scrollToBottom();
}

function renderRedundant(e) {
    const card = el('div', 'event-card');
    card.style.borderLeftColor = 'var(--accent-red)';
    card.style.borderLeftWidth = '3px';
    let html = '<div style="color:var(--accent-red); font-weight:600; margin-bottom:6px">⚠️ Redundancy Detected</div>';
    e.pairs.forEach(p => {
        html += `<div style="font-size:0.82rem; color:var(--text-secondary)">${p.a} ↔ ${p.b} — similarity: <span style="color:var(--accent-red)">${p.sim}</span></div>`;
    });
    card.innerHTML = html;
    arena.appendChild(card);
    scrollToBottom();
}

function renderClusters(e) {
    const card = el('div', 'event-card');
    let html = '<div style="font-size:0.78rem; color:var(--text-dim); font-weight:600; margin-bottom:8px">📦 SEMANTIC CLUSTERS</div><div class="cluster-list">';
    e.clusters.forEach((cluster, i) => {
        const isSimilar = cluster.length > 1;
        html += `<div class="cluster-item">
            <span class="cluster-badge">C${i + 1}</span>
            <span class="${isSimilar ? 'cluster-similar' : 'cluster-unique'}">${cluster.join(', ')}${isSimilar ? ' ← similar' : ' ← unique'}</span>
        </div>`;
    });
    html += '</div>';
    card.innerHTML = html;
    arena.appendChild(card);
    scrollToBottom();
}

function renderEvalStart(e) {
    const card = el('div', 'event-card vote-card');
    card.id = `eval-${e.name}`;
    card.innerHTML = `
        <div class="vote-header">${e.emoji} ${e.name} <span class="spinner"></span> <span style="font-size:0.78rem; color:var(--text-dim)">voting...</span></div>
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderEvalDone(e) {
    const card = document.getElementById(`eval-${e.name}`);
    if (!card) return;

    let chipsHtml = '';
    const sorted = Object.entries(e.scores).sort((a, b) => b[1] - a[1]);
    sorted.forEach(([name, score]) => {
        let cls = 'score-mid';
        if (score >= 7) cls = 'score-high';
        else if (score < 5) cls = 'score-low';
        chipsHtml += `<span class="vote-chip">${name} <span class="${cls}">${score}</span></span>`;
    });

    card.innerHTML = `
        <div class="vote-header">${e.emoji} ✅ ${e.name} voted</div>
        <div class="vote-scores">${chipsHtml}</div>
    `;
}

function renderWeights(e) {
    let html = `
        <div style="font-size:0.78rem; color:var(--text-dim); font-weight:600; margin-bottom:8px">⚖️ EVALUATOR RELIABILITY (BAYESIAN WEIGHTS)</div>
        <table class="weights-table">
            <tr><th>Evaluator</th><th>Weight</th><th>Std Dev</th><th>Verdict</th></tr>
    `;
    e.report.forEach(r => {
        let cls = 'weight-mid';
        if (r.weight >= 0.18) cls = 'weight-high';
        else if (r.weight < 0.14) cls = 'weight-low';
        html += `<tr>
            <td>${r.name}</td>
            <td class="${cls}">${r.weight.toFixed(3)}</td>
            <td>${r.std_dev.toFixed(2)}</td>
            <td>${r.verdict}</td>
        </tr>`;
    });
    html += '</table>';

    const card = el('div', 'event-card');
    card.innerHTML = html;
    arena.appendChild(card);
    scrollToBottom();
}

function renderStandings(e) {
    const medals = ['🥇', '🥈', '🥉'];
    const card = el('div', 'event-card standings-card');
    let html = '<div style="font-size:0.78rem; color:var(--text-dim); font-weight:600; padding:10px 16px">📊 STANDINGS</div>';

    e.standings.forEach((s, i) => {
        const isLast = i === e.standings.length - 1 && e.highlight_last;
        const isFirst = i === 0;
        const rank = i < 3 ? medals[i] : `${i + 1}.`;
        const barWidth = Math.max(0, Math.min(100, s.score * 10));
        const cls = isLast ? 'eliminated' : (isFirst ? 'winner' : '');

        html += `<div class="standing-row ${cls}">
            <span class="standing-rank">${rank}</span>
            <span class="standing-name">${s.emoji} ${s.name}${isLast ? ' ☠️' : ''}</span>
            <span class="standing-score">${s.score.toFixed(1)}</span>
            <div class="standing-bar-container">
                <div class="standing-bar" style="width:${barWidth}%"></div>
            </div>
        </div>`;
    });

    card.innerHTML = html;
    arena.appendChild(card);
    scrollToBottom();
}

function renderElimination(e) {
    const card = el('div', 'event-card elimination-card');
    card.innerHTML = `
        <div class="elimination-header">☠️ ${e.emoji} ${e.name} — ELIMINATED</div>
        <div class="elimination-reason">${escapeHtml(e.reason)}</div>
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderMutation(e) {
    const card = el('div', 'event-card mutation-card');
    card.innerHTML = `
        <div class="mutation-header">🧬 New Agent Born: ${e.name}</div>
        <div class="mutation-detail"><strong>Bred from:</strong> ${e.parents.join(' + ')}</div>
        <div class="mutation-detail"><strong>Traits:</strong> ${escapeHtml(e.traits)}</div>
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderSynthesisStart() {
    const card = el('div', 'event-card phase-card');
    card.style.borderColor = 'var(--accent-green)';
    card.style.boxShadow = 'var(--glow-green)';
    card.innerHTML = `
        <div class="phase-title" style="color:var(--accent-green)">🏁 FINAL SYNTHESIS</div>
        <div class="phase-gen">Merging top finalists' answers...</div>
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderFinalAnswer(e) {
    const card = el('div', 'event-card final-card');
    card.innerHTML = `
        <div class="final-label">🧠 Council Answer</div>
        <div class="final-answer">${escapeHtml(e.answer)}</div>
        <div class="final-meta">
            <span class="meta-item">Finalists: <span class="meta-value">${e.top_agent} 🥇 ${e.runner_up} 🥈</span></span>
            <span class="meta-item">Generations: <span class="meta-value">${e.stats.generations}</span></span>
            <span class="meta-item">LLM Calls: <span class="meta-value">${e.stats.total_calls}</span></span>
            <span class="meta-item">Time: <span class="meta-value">${e.stats.elapsed.toFixed(1)}s</span></span>
            ${e.stats.eliminated.length ? `<span class="meta-item">Eliminated: <span class="meta-value">${e.stats.eliminated.join(', ')}</span></span>` : ''}
        </div>
    `;
    arena.appendChild(card);
    scrollToBottom();
}

function renderError(e) {
    const card = el('div', 'event-card elimination-card');
    card.innerHTML = `<div class="elimination-header">❌ Error</div><div class="elimination-reason">${escapeHtml(e.message)}</div>`;
    arena.appendChild(card);
    scrollToBottom();
    onDone();
}

function onDone() {
    running = false;
    submitBtn.disabled = false;
    input.disabled = false;
    input.value = '';
    input.focus();
}

// ===== Helpers =====

function el(tag, className) {
    const e = document.createElement(tag);
    e.className = className;
    return e;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function scrollToBottom() {
    requestAnimationFrame(() => {
        window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
    });
}

// ===== Init =====
connect();
