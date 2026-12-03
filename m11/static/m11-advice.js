/* M11 Kill / Pivot advice: front-end component for the Startup Validator main page.

   It uses only the main page's own classes and CSS variables (.card .tag .good .warn .bad
   .muted .row blockquote dl), so it looks the same as the rest of the page and follows its
   light / dark theme. No build step, no dependencies.

   On the main page (served by M1-M5, which forwards /api/m11/* to the M11 service):
     <script src="/api/m11/static/m11-advice.js"></script>
     $('adviceBtn').onclick = () => M11Advice.run($('advice'),
         {report: REPORT.report, reportId: REPORT.id, button: $('adviceBtn')});

   API: M11Advice.request(report, opts) -> advice JSON (contracts/m11_advice_response.schema.json)
        M11Advice.render(element, advice)
        M11Advice.run(element, {report, reportId, button, refresh, base}) */
(function () {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const VERDICT_TAG = {proceed: 'good', pivot: 'warn', drop: 'bad'};
  const VERDICT_TEXT = {proceed: 'proceed to M9 / M10', pivot: 'pivot', drop: 'drop'};
  const CONF_TAG = {high: 'good', medium: 'warn', low: 'bad'};
  const QUOTES_PER_POINT = 3;

  async function request(report, {base = '/api/m11', reportId = null, refresh = false} = {}) {
    const r = await fetch(`${base}/advice`, {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({report, report_id: reportId, refresh})});
    const data = r.headers.get('content-type')?.includes('json') ? await r.json() : await r.text();
    if (!r.ok) throw new Error((data && data.detail) || r.statusText);
    return data;
  }

  function evidenceRefs(ids, byId) {
    const shown = ids.slice(0, QUOTES_PER_POINT).map(id => {
      const e = byId[id];
      if (!e) return `<blockquote><span class="tag bad">${esc(id)} not in the report</span></blockquote>`;
      const meta = [id, e.source, e.date].filter(Boolean).map(esc).join(' · ');
      const link = e.url ? ` <a href="${esc(e.url)}" target="_blank" rel="noopener">source</a>` : '';
      return `<blockquote>${esc(e.original || e.text)} <span class="muted">[${meta}]</span>${link}</blockquote>`;
    }).join('');
    const more = ids.length > QUOTES_PER_POINT
      ? `<div class="muted">+ ${ids.length - QUOTES_PER_POINT} more: ${ids.slice(QUOTES_PER_POINT).map(esc).join(', ')}</div>` : '';
    return shown + more;
  }

  function points(title, list, byId) {
    if (!list || !list.length) return '';
    return `<p><b>${esc(title)}</b></p>` + list.map(p =>
      `<div class="pain"><div>${esc(p.claim)}</div>${evidenceRefs(p.evidence_ids || [], byId)}</div>`).join('');
  }

  function bullets(title, list) {
    if (!list || !list.length) return '';
    return `<p><b>${esc(title)}</b></p><ul>${list.map(x => `<li>${esc(x)}</li>`).join('')}</ul>`;
  }

  function render(el, a) {
    const byId = Object.fromEntries((a.evidence || []).map(e => [e.id, e]));
    const ag = a.agreement || {};
    const notes = [...(a.gate_notes || []), ...(a.service_notes || [])];
    const runs = (a.runs || []).map(r => `<tr><td>${r.run + 1}</td><td>${esc(r.verdict ?? '—')}</td>
        <td>${esc(r.raw_confidence ?? '—')} → ${esc(r.confidence ?? '—')}</td>
        <td>${r.valid ? '<span class="tag good">valid</span>' : '<span class="tag bad">invalid</span>'}${r.retried ? ' <span class="tag warn">retried</span>' : ''}</td>
        <td>${r.cache_hit ? 'cached' : (r.prompt_tokens + r.completion_tokens) + ' tokens'}</td></tr>`).join('');
    const m = a.meta || {};
    el.innerHTML = `<div class="card">
      <p><b>Advice (M11):</b> <span class="tag ${VERDICT_TAG[a.verdict] || ''}">${esc(VERDICT_TEXT[a.verdict] || a.verdict)}</span>
        <span class="tag ${CONF_TAG[a.confidence] || ''}">confidence ${esc(a.confidence)}</span>
        <span class="muted">${ag.majority ?? '?'} of ${ag.runs ?? '?'} runs agree</span></p>
      ${a.verdict === 'pivot' && a.pivot_target ? `<p><b>Pivot direction:</b> ${esc(a.pivot_target)}</p>${evidenceRefs(a.pivot_evidence_ids || [], byId)}` : ''}
      ${points('Why', a.reasons, byId)}
      ${points('Counter-evidence and risks', a.counter_evidence, byId)}
      ${bullets('Missing evidence', a.key_gaps)}
      ${bullets('Next steps', a.next_steps)}
      ${notes.length ? `<p class="muted">${notes.map(esc).join('<br>')}</p>` : ''}
      <p class="muted">Advice only: saving, changing or confirming the idea is never blocked.</p>
      <details><summary class="muted">How M11 decided</summary>
        <dl><dt>prompt</dt><dd>${esc(m.prompt_version)} (frozen) · converter ${esc(m.converter_version)}</dd>
          <dt>model</dt><dd>${esc(m.model)}, temperature ${esc(m.temperature)}, ${esc(m.runs_requested)} runs, majority vote</dd>
          <dt>input</dt><dd>${(a.evidence || []).length} evidence items from the report</dd>
          <dt>tokens</dt><dd>${esc((m.prompt_tokens || 0) + (m.completion_tokens || 0))}</dd>
          <dt>advice id</dt><dd>${esc(a.advice_id)}${a.report_id ? ' · report ' + esc(a.report_id) : ''}</dd></dl>
        <table><thead><tr><th>run</th><th>verdict</th><th>confidence (raw → final)</th><th>check</th><th>cost</th></tr></thead>
          <tbody>${runs}</tbody></table>
      </details></div>`;
  }

  async function run(el, {report, reportId = null, button = null, refresh = false, base = '/api/m11'} = {}) {
    if (button) button.disabled = true;
    el.textContent = 'Asking M11…';
    try {
      render(el, await request(report, {base, reportId, refresh}));
    } catch (e) {
      el.textContent = 'Advice unavailable (' + e.message + '). Save, change and confirm still work.';
    }
    if (button) button.disabled = false;
  }

  window.M11Advice = {request, render, run};
})();
