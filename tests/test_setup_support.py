"""Diagnostic commands, bounded execution, and the local HTTP boundary."""
import io
import json
import os
import sys
from types import SimpleNamespace

import pytest
import server as app
import setup_support as setup


def test_catalog_never_executes_commands_and_does_not_read_manuscripts(monkeypatch, tmp_path):
    monkeypatch.setattr(setup, '_execute', lambda argv: pytest.fail('catalog executed a command'))
    monkeypatch.setenv('OPENAI_API_KEY', 'do-not-disclose')
    result = setup.catalog(tmp_path / 'voice.onnx')
    assert {f['id'] for f in result['features']} == set(setup.FEATURES)
    assert 'do-not-disclose' not in json.dumps(result)
    assert all('argv' not in c for f in result['features'] for c in f['checks'])


def test_missing_program_has_a_next_step_and_never_runs(monkeypatch, tmp_path):
    monkeypatch.setattr(setup.shutil, 'which', lambda name: None)
    monkeypatch.setattr(setup, '_execute', lambda argv: pytest.fail('missing executable was run'))
    result = setup.run_check('pdfinfo', tmp_path / 'voice.onnx')
    assert result['status'] == 'unavailable'
    assert result['exit_code'] is None
    assert 'Poppler' in result['next_step']


def test_namespace_failure_is_distinct_from_missing_tools(monkeypatch, tmp_path):
    monkeypatch.setattr(setup.platform, 'system', lambda: 'Linux')
    monkeypatch.setattr(setup.shutil, 'which', lambda name: '/usr/bin/' + name)
    monkeypatch.setattr(setup, '_execute', lambda argv: (1, 'bwrap: Operation not permitted', False, False))
    result = setup.run_check('isolation', tmp_path / 'voice.onnx')
    assert result['status'] == 'failed'
    assert 'permissions' in result['next_step']
    assert 'Operation not permitted' in result['output']


def test_unsupported_platform_and_frozen_runtime_do_not_launch(monkeypatch, tmp_path):
    monkeypatch.setattr(setup.platform, 'system', lambda: 'Windows')
    monkeypatch.setattr(setup.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(setup, '_execute', lambda argv: pytest.fail('unsupported command ran'))
    assert setup.run_check('isolation', tmp_path)['status'] == 'unavailable'
    assert setup.run_check('python', tmp_path)['status'] == 'unavailable'


def test_actual_python_command_and_missing_voice_files(tmp_path):
    result = setup.run_check('python', tmp_path / 'missing.onnx')
    assert result['status'] == 'passed'
    assert 'Python ' in result['output']
    assert result['exit_code'] == 0
    result = setup.run_check('voice', tmp_path / 'missing.onnx')
    assert result['status'] == 'failed'
    assert 'Voice model: missing' in result['output']


def test_command_ids_cannot_supply_shell_input(tmp_path):
    for value in ('python; touch stolen', 'pip', '--version', '../python'):
        with pytest.raises(ValueError):
            setup.run_check(value, tmp_path)


def test_clean_environment_and_temporary_working_directory(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'do-not-inherit')
    code, output, timeout, limited = setup._execute([sys.executable, '-I', '-c',
        "import os; print(os.environ.get('OPENAI_API_KEY', 'absent')); print(os.listdir('.'))"])
    assert code == 0
    assert output == 'absent\n[]\n'
    assert not timeout and not limited


def test_bounded_output_and_timeout(monkeypatch):
    monkeypatch.setattr(setup, 'OUTPUT_LIMIT', 1024)
    _, output, _, limited = setup._execute([sys.executable, '-I', '-c', "print('x'*100000)"])
    assert limited and len(output) == 1024
    monkeypatch.setattr(setup, 'TIMEOUT', 0.1)
    _, _, timeout, _ = setup._execute([sys.executable, '-I', '-c', 'import time; time.sleep(10)'])
    assert timeout


def test_concurrent_runs_rejected_and_execution_failure_unlocks(monkeypatch, tmp_path):
    setup._RUN_LOCK.acquire()
    try:
        with pytest.raises(ValueError, match='Another diagnostic'):
            setup.run_check('python', tmp_path)
    finally:
        setup._RUN_LOCK.release()
    def failure(argv):
        raise OSError('private diagnostic')
    monkeypatch.setattr(setup, '_execute', failure)
    result = setup.run_check('python', tmp_path)
    assert result['status'] == 'failed'
    assert 'private diagnostic' not in result['output']
    assert setup._RUN_LOCK.acquire(blocking=False)
    setup._RUN_LOCK.release()


def request(method, path, body=None, local=True, headers=None):
    handler = object.__new__(app.RefinerHandler)
    handler.server = SimpleNamespace(project_history_enabled=local)
    handler.client_address = ('127.0.0.1', 12345)
    handler.path = path
    raw = json.dumps(body or {}).encode()
    handler.headers = {'Host': '127.0.0.1:8765', 'Content-Type': 'application/json', 'Content-Length': str(len(raw)), **(headers or {})}
    handler.rfile = io.BytesIO(raw)
    handler.wfile = io.BytesIO()
    status = []
    handler.send_response = lambda code: status.append(code)
    handler.send_header = lambda *a: None
    handler.end_headers = lambda: None
    getattr(handler, 'do_' + method)()
    return status[0], handler.wfile.getvalue()


def test_run_requires_local_origin_confirmation_and_only_check_id(monkeypatch):
    calls = []
    monkeypatch.setattr(setup, 'run_check', lambda *a, **kw: calls.append(a) or {'id':'python', 'status':'passed', 'output':'Python', 'exit_code':0})
    assert request('POST', '/api/setup/run', {'check': 'python'})[0] == 400
    assert request('POST', '/api/setup/run', {'check': 'python', 'confirmed': True}, local=False)[0] == 403
    assert request('POST', '/api/setup/run', {'check': 'python', 'confirmed': True}, headers={'Origin': 'https://untrusted.example'})[0] == 403
    assert request('POST', '/api/setup/run', {'check': 'python', 'confirmed': True, 'command': 'bad'})[0] == 400
    assert not calls
    assert request('POST', '/api/setup/run', {'check': 'python', 'confirmed': True})[0] == 200
    assert calls == [('python',)]


def test_unknown_check_and_nonstring_rejected():
    assert request('POST', '/api/setup/run', {'check': 'arbitrary', 'confirmed': True})[0] == 400
    assert request('POST', '/api/setup/run', {'check': [], 'confirmed': True})[0] == 400


def test_status_is_local_and_static_assets_are_served():
    assert request('GET', '/api/setup/status', local=False)[0] == 403
    assert request('GET', '/api/setup/status')[0] == 200
    for path in ('/first-start', '/setup-panel.js', '/setup-panel.css'):
        status, content = request('GET', path)
        assert status == 200 and content


def test_qwen_uses_existing_connection_and_only_structured_facts(monkeypatch, tmp_path):
    cfg = {'provider':'local_vllm', 'model':'Qwen3-local', 'base_url':'http://127.0.0.1:8001/v1', 'api_key':'private-key'}
    monkeypatch.setattr(app, 'get_effective_llm_config', lambda: cfg)
    calls = []
    monkeypatch.setattr(app, 'call_local_llm', lambda messages, **options: calls.append((messages, options)) or 'Check the host permissions.')
    raw = {'id':'isolation', 'status':'failed', 'exit_code':1, 'output':'Operation not permitted /home/private/project token=secret'}
    summary = setup.diagnostic_summary(raw)
    body = {'feature':'pdf', 'checks':[summary], 'connection':app._setup_qwen_connection(cfg)['connection'], 'confirmed':True}
    assert app._setup_qwen_advice(body)['model'] == 'Qwen3-local'
    messages, options = calls[0]
    assert 'permission_denied' in messages[1]['content']
    assert '/home/private' not in json.dumps(messages) and 'secret' not in json.dumps(messages)
    assert options['bounded_config'] == cfg
    assert options['max_tokens'] == 650
    assert options['task'] == 'setup_advice'
    cfg['base_url'] = 'http://127.0.0.1:9001/v1'
    with pytest.raises(ValueError, match='changed'):
        app._setup_qwen_advice(body)
    assert len(calls) == 1


def test_advice_rejects_raw_logs_and_non_qwen_provider(monkeypatch):
    monkeypatch.setattr(app, 'call_local_llm', lambda *a, **k: pytest.fail('unexpected inference'))
    with pytest.raises(ValueError):
        setup.advice_context('pdf', [{'id':'pdfinfo', 'status':'failed', 'exit_code':1, 'finding':'command_failed', 'output':'private log'}])
    assert not app._setup_qwen_connection({'provider':'chatgpt','model':'Qwen'})['available']
    assert not app._setup_qwen_connection({'provider':'local_vllm','model':'another-model'})['available']
    assert request('POST', '/api/setup/advice', {}, local=False)[0] == 403
    assert request('POST', '/api/setup/advice', {})[0] == 400


def test_qwen_failure_keeps_diagnostics_and_hides_provider_details(monkeypatch):
    cfg = {'provider':'local_vllm', 'model':'Qwen3', 'base_url':'http://127.0.0.1:8001/v1'}
    monkeypatch.setattr(app, 'get_effective_llm_config', lambda: cfg)
    def fail(*a, **k):
        raise RuntimeError('secret token in a provider error')
    monkeypatch.setattr(app, 'call_local_llm', fail)
    body = {'feature':'dictation', 'checks':[{'id':'av','status':'failed','exit_code':1,'finding':'missing_dependency'}],
            'confirmed':True, 'connection':app._setup_qwen_connection(cfg)['connection']}
    response = app._setup_qwen_advice(body)
    assert 'still available' in response['error']
    assert 'secret' not in response['error']


def test_missing_pdflatex_routes_to_setup_without_running_compiler(tmp_path, monkeypatch):
    root = tmp_path / 'paper'
    root.mkdir()
    (root / 'main.tex').write_text('\\documentclass{article}\n\\begin{document}\nDemo.\n\\end{document}\n')
    monkeypatch.setattr(app, 'THESIS_ROOT', root)
    monkeypatch.setattr(app, 'BUILD_DIR', tmp_path / 'build')
    monkeypatch.setattr(app.shutil, 'which', lambda name: None)
    monkeypatch.setattr(app.subprocess, 'Popen', lambda *a, **k: pytest.fail('compiler started without prerequisites'))
    result = app.run_pdflatex_isolated('snippet', 'main.tex', snippet_tex='Demo.')
    assert result['success'] is False
    assert result['setup_feature'] == 'compile'
    assert 'missing' in result['error_info']['message']
