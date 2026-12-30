// SPDX-License-Identifier: AGPL-3.0-or-later
window.BeyondEditorSetup = (() => {
  const dialog = document.createElement('dialog');
  dialog.id = 'setupPanel';
  dialog.setAttribute('aria-labelledby', 'setupTitle');
  dialog.innerHTML = `
    <div class="setup-heading"><div><small>BEYONDEDITOR · DIAGNOSTICS</small><h2 id="setupTitle">Let’s find what’s missing</h2></div>
      <button type="button" data-close aria-label="Close setup">×</button></div>
    <p>Choose a feature, review a command, then run its check. Results appear here. Your work stays open.</p>
    <p id="setupHost"></p>
    <label for="setupFeature">What are you trying to do?</label>
    <select id="setupFeature">
      <option value="editing">Write and edit</option><option value="pdf">Convert PDF to LaTeX</option>
      <option value="compile">Compile a PDF</option><option value="layout">Preserve PDF layout</option>
      <option value="narration">Read aloud</option><option value="dictation">Dictate</option>
      <option value="chatgpt">Connect ChatGPT</option><option value="models">Connect local or remote AI</option>
    </select>
    <p id="setupStatus" role="status" aria-live="polite"></p>
    <section id="setupResult" aria-label="Feature diagnostics"></section>
    <section id="setupAssistant" aria-label="Optional Qwen explanation">
      <h3>Explain this with Qwen <small>OPTIONAL</small></h3>
      <p id="setupAssistantInfo"></p>
      <button type="button" id="setupReviewAdvice">Review summary for Qwen</button>
      <button type="button" id="setupModels">Open Models &amp; Activity</button>
      <div id="setupAdvicePreview" hidden><p>Only these facts will be sent. Raw output, paths and manuscript text are excluded.</p>
        <pre id="setupAdviceFacts"></pre><button type="button" id="setupSendAdvice">Send this summary</button></div>
      <p id="setupAdviceStatus" role="status" aria-live="polite"></p>
      <pre id="setupAdviceText" hidden></pre>
    </section>
    <div class="setup-actions"><button type="button" id="setupRefresh">Refresh available checks</button>
      <button type="button" data-close>Return to my work</button></div>
    <p class="setup-note">Commands run on the machine hosting BeyondEditor, which may be different from this device.
      These checks install nothing and do not send your manuscript to an AI service. Output may contain local paths; review it before sharing.</p>
    <a href="/first-start" target="_blank" rel="noopener">First-start guide</a>`;
  document.body.append(dialog);
  const $ = id => dialog.querySelector('#' + id);
  const select = $('setupFeature'), status = $('setupStatus'), result = $('setupResult');
  let report = null, running = null, loading = false, opener = null, advising = false, adviceRequest = null;
  const results = new Map();
  const labels = {passed:'Passed', failed:'Needs attention', unavailable:'Unavailable', timeout:'Timed out', limited:'Output limit reached'};
  function node(tag, text, parent = result) {
    const el = document.createElement(tag); el.textContent = text; parent.append(el); return el;
  }
  function button(text, action, parent = result) { const el = node('button', text, parent); el.type = 'button'; el.onclick = action; return el; }
  function link(text, href) { const el = node('a', text); el.href = href; el.target = '_blank'; el.rel = 'noopener'; return el; }
  function showResult(check, host) {
    host.replaceChildren();
    const data = results.get(check.id);
    if (!data) return;
    const badge = node('span', labels[data.status] || 'Needs review', host); badge.className = 'setup-badge'; badge.dataset.status = data.status;
    node('p', `Exit code: ${data.exit_code ?? 'not started'} · ${data.duration_ms} ms`, host).className = 'setup-note';
    if (data.command !== check.command) node('pre', data.command, host);
    const output = node('pre', data.output, host); output.className = 'setup-output'; output.tabIndex = 0;
    output.setAttribute('aria-label', check.title + ' output');
    node('p', data.next_step, host);
  }
  async function run(check, output) {
    if (running || advising) return;
    running = check.id;
    results.delete(check.id); output.replaceChildren();
    select.disabled = $('setupRefresh').disabled = true;
    result.querySelectorAll('[data-run]').forEach(el => el.disabled = true);
    status.textContent = `Running ${check.title} on the server…`;
    const abort = new AbortController(), timer = setTimeout(() => abort.abort(), 20000);
    try {
      const response = await fetch('/api/setup/run', {method:'POST', signal:abort.signal, headers:{'Content-Type':'application/json'}, body:JSON.stringify({check:check.id, confirmed:true})});
      const data = await response.json();
      if (!response.ok) throw Error(data.error || 'The check could not run.');
      results.set(check.id, data); showResult(check, output); resetAdvice();
      status.textContent = `${check.title}: ${labels[data.status] || 'finished'}. Read the output and next step below.`;
      output.scrollIntoView({block:'nearest'});
    } catch (error) {
      status.textContent = error.name === 'AbortError' ? 'The response did not arrive. The server limits checks to ten seconds; refresh before retrying.' : error.message;
    } finally {
      clearTimeout(timer); running = null;
      select.disabled = $('setupRefresh').disabled = false;
      result.querySelectorAll('[data-run]').forEach(el => el.disabled = false);
      resetAdvice();
    }
  }
  function render() {
    result.replaceChildren();
    const feature = report?.features?.find(item => item.id === select.value);
    if (!feature) return;
    node('h3', feature.title); node('p', feature.message);
    for (const check of feature.checks) {
      const card = node('section', ''); card.className = 'setup-check'; card.dataset.check = check.id;
      node('h4', check.title, card);
      const preview = node('pre', check.command, card); preview.className = 'setup-command'; preview.tabIndex = 0;
      preview.setAttribute('aria-label', check.title + ' command');
      if (check.unavailable) node('p', check.unavailable, card);
      const output = document.createElement('div'); output.className = 'setup-check-result';
      const runButton = button('Run check', () => run(check, output), card); runButton.dataset.run = check.id;
      runButton.setAttribute('aria-label', 'Run ' + check.title + ' check');
      card.append(output); showResult(check, output);
    }
    if (['models','chatgpt'].includes(feature.id)) button('Open Models & Activity', () => {
      dialog.close(); if (typeof openPartnerTool === 'function') openPartnerTool('log');
    });
    if (feature.id === 'narration') node('p', 'If narration is generated but silent, check browser playback permissions, mute and the selected output device. These server checks cannot hear your speakers.');
    if (feature.id === 'dictation') node('p', 'If an install fails in av/logging.pyx with a noexcept or Cython error, check the Python version, PyAV version and dependency conflicts below. Prefer a compatible prebuilt wheel; do not edit PyAV source or install voice tools just to enable PDF compilation.');
    resetAdvice();
    link('Open installation instructions', 'https://github.com/daveabiy/beyondeditor/blob/main/docs/README.md#installation-options');
  }
  async function refresh() {
    if (running || loading || advising) return;
    loading = true; report = null; result.replaceChildren();
    select.disabled = $('setupRefresh').disabled = true;
    status.textContent = 'Loading available checks. No commands run until you press Run check.';
    try {
      const response = await fetch('/api/setup/status', {cache:'no-store'});
      const data = await response.json();
      if (!response.ok) throw Error(data.error || 'Setup checks are unavailable.');
      report = data;
      $('setupHost').textContent = `Server: ${data.system} · ${data.architecture} · Python ${data.python}`;
      status.textContent = 'Choose a check below. Each command stops after ten seconds and returns a limited text result.';
      render();
    } catch (error) { status.textContent = error.message || 'Could not reach BeyondEditor. Check that the server is still running.'; }
    finally { loading = false; select.disabled = $('setupRefresh').disabled = false; }
  }
  function selectedFacts() {
    const feature = report?.features?.find(item => item.id === select.value);
    return (feature?.checks || []).map(check => results.get(check.id)?.summary).filter(Boolean);
  }
  function resetAdvice() {
    if (advising) return;
    adviceRequest = null;
    $('setupAdvicePreview').hidden = $('setupAdviceText').hidden = true;
    $('setupAdviceStatus').textContent = '';
    const assistant = report?.assistant;
    $('setupAssistantInfo').textContent = assistant?.available ? `Selected model: ${assistant.model}. ${assistant.message}` : assistant?.message || 'Qwen explanations become available after selecting a Qwen model in Models & Activity. Basic diagnostics work without AI.';
    $('setupReviewAdvice').disabled = !assistant?.available || !selectedFacts().length || !!running;
  }
  $('setupModels').onclick = () => { dialog.close(); if (typeof openPartnerTool === 'function') openPartnerTool('log'); };
  $('setupReviewAdvice').onclick = () => {
    if (running || advising || !report?.assistant?.available) return;
    const checks = selectedFacts(); if (!checks.length) return;
    adviceRequest = {feature:select.value, checks, connection:report.assistant.connection, confirmed:true};
    $('setupAdviceFacts').textContent = JSON.stringify({feature:select.value, server:report.server, checks}, null, 2);
    $('setupAdvicePreview').hidden = false;
    $('setupSendAdvice').focus();
  };
  $('setupSendAdvice').onclick = async () => {
    if (!adviceRequest || running || advising) return;
    const request = adviceRequest; adviceRequest = null; advising = true;
    $('setupAdvicePreview').hidden = true;
    $('setupAdviceText').hidden = true;
    select.disabled = $('setupRefresh').disabled = $('setupReviewAdvice').disabled = true;
    result.querySelectorAll('[data-run]').forEach(el => el.disabled = true);
    $('setupAdviceStatus').textContent = 'Asking the configured Qwen model…';
    const abort = new AbortController(), timer = setTimeout(() => abort.abort(), 55000);
    try {
      const response = await fetch('/api/setup/advice', {method:'POST', signal:abort.signal, headers:{'Content-Type':'application/json'}, body:JSON.stringify(request)});
      const data = await response.json();
      if (!response.ok) throw Error(data.error || 'Qwen is unavailable. Use the diagnostic results and instructions.');
      $('setupAdviceText').textContent = data.advice;
      $('setupAdviceText').hidden = false;
      $('setupAdviceStatus').textContent = `Suggestion from ${data.model}. Nothing was installed or executed. Review the advice before changing your environment.`;
    } catch (error) {
      $('setupAdviceStatus').textContent = error.name === 'AbortError' ? 'Qwen did not respond in time. Basic checks remain available.' : error.message;
    } finally {
      clearTimeout(timer); advising = false;
      select.disabled = $('setupRefresh').disabled = false;
      $('setupReviewAdvice').disabled = !report?.assistant?.available || !selectedFacts().length;
      result.querySelectorAll('[data-run]').forEach(el => el.disabled = false);
    }
  };
  $('setupRefresh').onclick = refresh;
  select.onchange = () => { status.textContent = 'Choose a check below. Previous results are kept for this page session.'; render(); };
  dialog.querySelectorAll('[data-close]').forEach(el => el.onclick = () => dialog.close());
  function open(feature = 'editing') {
    if (!running && !loading && !advising) {
      select.value = [...select.options].some(option => option.value === feature) ? feature : 'editing';
      if (report) render(); else refresh();
    }
    if (!dialog.open) { opener = document.activeElement?.closest('#toolsMenu')?.querySelector('summary') || document.activeElement; dialog.showModal(); }
  }
  dialog.addEventListener('close', () => { if (opener?.isConnected && opener.getClientRects().length) opener.focus(); });
  document.addEventListener('click', event => {
    const target = event.target.closest('[data-setup-feature]');
    if (target) {
      event.preventDefault();
      const menu = target.closest('details');
      open(target.dataset.setupFeature);
      if (menu) menu.open = false;
    }
  });
  window.StudioWorkspace?.commands?.set('Setup & help', () => open());
  return {open};
})();
