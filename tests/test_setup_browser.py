"""Real browser setup flows; commands run only against a disposable local session."""
from pathlib import Path
import threading

import pytest
import server as app
from test_agent_environment import manuscript


def test_first_start_without_server(tmp_path):
    pw = pytest.importorskip('playwright.sync_api')
    with pw.sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        page = browser.new_page(viewport={'width': 1200, 'height': 950})
        page.set_default_timeout(5000)
        errors, network = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda request: network.append(request.url) if request.url.startswith('http') else None)
        page.goto((Path(__file__).resolve().parents[1] / 'start.html').as_uri())
        page.screenshot(path=str(tmp_path / 'first-start.png'), full_page=True)
        for device, executable in [('windows', 'Scripts'), ('ubuntu', '.venv/bin/python')]:
            page.select_option('#device', device)
            page.click('#next')
            pw.expect(page.locator('#step')).to_contain_text('First, let’s check Python')
            page.click('#next')
            pw.expect(page.locator('#step')).to_contain_text(executable)
            page.click('#next')
            pw.expect(page.locator('#step')).to_contain_text('What do you want to do?')
            page.locator('.chip', has_text='Read aloud').locator('input').check()
            page.click('#next')
            pw.expect(page.locator('#step')).to_contain_text('Connect AI (optional)')
            page.select_option('#provider', 'bridge')
            page.click('#next')
            pw.expect(page.locator('a', has_text='Open BeyondEditor')).to_have_attribute('href', 'http://127.0.0.1:8765')
            pw.expect(page.locator('#step')).to_contain_text('voice model')
            for _ in range(5):
                page.click('#back')
            pw.expect(page.locator('#step')).to_contain_text('Where will BeyondEditor run?')
        page.select_option('#device', 'unknown')
        page.click('#next')
        pw.expect(page.locator('#next')).to_be_disabled()
        page.set_viewport_size({'width': 390, 'height': 844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors and not network
        browser.close()


def test_run_diagnostic_and_preserve_work(manuscript, monkeypatch, tmp_path):
    pw = pytest.importorskip('playwright.sync_api')
    original = manuscript.read_bytes()
    advice_calls = []
    monkeypatch.setattr(app, 'get_effective_llm_config', lambda: {'provider':'local_vllm', 'model':'Qwen3-fixture', 'base_url':'http://127.0.0.1:8001/v1', 'api_key':'private-key'})
    def advice(messages, **options):
        advice_calls.append((messages, options))
        return 'Fixture advice: this Python check passed. Run the compiler check next.'
    monkeypatch.setattr(app, 'call_local_llm', advice)
    with app.ThreadedHTTPServer(('127.0.0.1', 0), app.RefinerHandler) as server:
        server.project_history_enabled = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with pw.sync_playwright() as runtime:
                browser = runtime.chromium.launch()
                page = browser.new_page(viewport={'width': 1440, 'height': 1000})
                page.set_default_timeout(7000)
                errors, runs = [], []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('request', lambda req: runs.append(req.post_data_json) if req.url.endswith('/api/setup/run') else None)
                page.route('https://**', lambda route: route.abort())
                page.route('**/api/llm_status', lambda route: route.fulfill(json={'online': False, 'config': {'model': ''}}))
                page.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw Error('Storage disabled')}})")
                page.goto(f'http://127.0.0.1:{server.server_port}')
                page.wait_for_function("() => typeof getActiveBlock === 'function' && getActiveBlock() && window.BeyondEditorSetup")
                page.click('#toolsBtn')
                page.click('#setupHelpBtn')
                pw.expect(page.locator('[data-check=python]')).to_be_visible()
                assert not runs
                preview = page.locator('[data-check=python] .setup-command').inner_text()
                assert '-I -c' in preview
                page.locator('[data-run=python]').focus()
                page.keyboard.press('Enter')
                pw.expect(page.locator('[data-check=python] .setup-badge')).to_have_text('Passed')
                pw.expect(page.locator('[data-check=python] .setup-output')).to_contain_text('Python ')
                assert runs == [{'check': 'python', 'confirmed': True}]
                assert not advice_calls
                page.click('#setupReviewAdvice')
                pw.expect(page.locator('#setupAdviceFacts')).to_contain_text('exit_code')
                assert 'private-key' not in page.locator('#setupAdviceFacts').inner_text()
                assert not advice_calls
                page.click('#setupSendAdvice')
                pw.expect(page.locator('#setupAdviceText')).to_contain_text('Fixture advice')
                assert len(advice_calls) == 1
                assert len(runs) == 1
                assert advice_calls[0][1]['bounded_config']['model'] == 'Qwen3-fixture'
                page.screenshot(path=str(tmp_path / 'diagnostics.png'))
                page.keyboard.press('Escape')
                pw.expect(page.locator('#setupPanel')).to_be_hidden()
                pw.expect(page.locator('#toolsBtn')).to_be_focused()
                # A failed import keeps its dialog and selected file while diagnostics opens on top.
                page.evaluate('openPdfImport()')
                page.route('**/api/pdf_import/inspect?*', lambda route: route.fulfill(status=400, json={'error': 'PDF import requires pdfinfo from Poppler.'}))
                page.set_input_files('#pdfImportFile', {'name': 'demo.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 synthetic'})
                page.locator('#pdfImportForm button').click()
                page.locator('#pdfImportStatus [data-setup-feature=pdf]').click()
                pw.expect(page.locator('#setupFeature')).to_have_value('pdf')
                assert page.locator('#pdfImportDialog').get_attribute('open') is not None
                page.route('**/api/setup/run', lambda route: route.fulfill(json={'id':'pdfinfo', 'command':'pdfinfo -v', 'exit_code':None, 'duration_ms':0, 'status':'unavailable', 'output':'<img src=x onerror=alert(1)> Missing pdfinfo', 'next_step':'Install Poppler on the server.'}))
                page.click('[data-run=pdfinfo]')
                pw.expect(page.locator('[data-check=pdfinfo] .setup-output')).to_contain_text('<img src=x')
                assert page.locator('#setupPanel img').count() == 0
                page.set_viewport_size({'width': 390, 'height': 844})
                bounds = page.locator('#setupPanel').bounding_box()
                assert bounds['x'] >= 0 and bounds['x'] + bounds['width'] <= 391
                page.screenshot(path=str(tmp_path / 'diagnostics-mobile.png'))
                page.get_by_role('button', name='Return to my work', exact=True).click()
                pw.expect(page.locator('#pdfImportDialog')).to_be_visible()
                assert page.locator('#pdfImportFile').evaluate('(el) => el.files[0].name') == 'demo.pdf'
                assert manuscript.read_bytes() == original
                assert not errors
                browser.close()
        finally:
            server.shutdown()
