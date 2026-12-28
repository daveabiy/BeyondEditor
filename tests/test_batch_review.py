# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline batch review regressions using disposable saved LaTeX."""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import server as app
import batch_review


@pytest.fixture
def batch_project(tmp_path, monkeypatch):
    root = tmp_path / 'paper'
    root.mkdir()
    (root / 'chapters').mkdir()
    (root / 'main.tex').write_text('\\documentclass{article}\n\\begin{document}\n\\input{chapters/a}\\input{chapters/b}\n\\end{document}\n')
    (root / 'chapters/a.tex').write_text('\\section{Method}\nFirst synthetic claim about method.\n\nSecond paragraph about measurement.\n')
    (root / 'chapters/b.tex').write_text('\\section{Results}\nResult is four in this test.\n')
    state_dir = tmp_path / 'private'
    state_dir.mkdir()
    monkeypatch.setattr(app, 'THESIS_ROOT', root)
    monkeypatch.setattr(app, 'STATE_DIR', state_dir)
    monkeypatch.setattr(app, 'STATE_FILE', state_dir / 'review_state.json')
    config = {'provider':'local_vllm', 'model':'fixture', 'base_url':'http://127.0.0.1:8001/v1',
              'api_key':'test-only', 'max_tokens':120, 'temperature':0.2, 'routine_model':'auto'}
    monkeypatch.setattr(app, 'get_effective_llm_config', lambda: dict(config))
    calls = []
    def generate(messages, **kwargs):
        calls.append((messages,kwargs))
        return json.dumps({'questions':[{'question':f'How is observation {len(calls)} supported?',
            'target_quote':'Second paragraph about measurement.', 'category':'Evidence', 'why':'Check support.'}]})
    monkeypatch.setattr(app, 'call_local_llm', generate)
    return root, config, calls


def plan(root, **kwargs):
    return batch_review.handle(app, {'action':'plan', 'project':app.repository_id(), 'root':'main.tex', **kwargs})


def test_plan_and_run_sections_preserves_originals(batch_project):
    root, config, calls = batch_project
    originals = {p:p.read_bytes() for p in root.rglob('*.tex')}
    result = plan(root, types=['advisor','critic'])
    assert not calls and result['planned_calls'] == 4
    assert [i['file'] for i in result['items']] == ['chapters/a.tex']*2 + ['chapters/b.tex']*2
    assert all(i['start_line'] == 1 for i in result['items'])
    for _ in range(4):
        result = batch_review.handle(app, {'action':'step','id':result['id']})
    assert all(i['status'] == 'completed' for i in result['items'])
    assert len(calls) == 4
    assert all(c[1]['bounded_config']['model'] == 'fixture' for c in calls)
    assert {p:p.read_bytes() for p in originals} == originals
    state = app.load_state(strict=True)
    assert len(state['batch_completed']) == 4
    questions = [q for b in state['blocks'].values() for q in b.get('questions',[])]
    assert len(questions) == 4
    anchored = [q for q in questions if q['target_quote']]
    assert len(anchored) == 2
    raw = app.parse_tex_into_blocks('chapters/a.tex', state, grouping_mode='zoomed')
    assert any(q.get('batch_item') for block in raw if 'Second paragraph' in block['content'] for q in block['questions'])
    assert not list(root.rglob('*.json'))
    assert 'test-only' not in (app.STATE_DIR/'batch-jobs'/f"{result['id']}.json").read_text()


def test_select_section_and_paragraph_and_missing_include(batch_project):
    root, _, calls = batch_project
    source = root/'main.tex'
    source.write_text(source.read_text()+'% \\input{ignored}\n\\input{missing}\n')
    section = plan(root, file='chapters/a.tex', section='Method', unit='paragraph', types=['reader'])
    assert len(section['items']) == 2 and section['missing'][0]['include'] == 'missing'
    one = plan(root, file='chapters/a.tex', line=4, unit='paragraph')
    assert len(one['items']) == 1 and one['items'][0]['start_line'] == 4
    with pytest.raises(ValueError, match='not included'):
        plan(root, file='not-included.tex')
    assert not calls


def test_source_and_model_changes_are_not_sent(batch_project):
    root, config, calls = batch_project
    job = plan(root, file='chapters/a.tex', types=['reader'])
    (root/'chapters/a.tex').write_text('Changed saved file.')
    out = batch_review.handle(app, {'action':'step','id':job['id']})
    assert out['items'][0]['status'] == 'stale' and not calls
    job = plan(root, file='chapters/b.tex', types=['critic'])
    config['model'] = 'another-model'
    with pytest.raises(ValueError, match='changed'):
        batch_review.handle(app, {'action':'step','id':job['id']})
    assert not calls


def test_resume_running_item_and_retry(batch_project):
    root, config, calls = batch_project
    job = plan(root, file='chapters/a.tex', types=['reader'])
    stored = batch_review.load(app, job['id'])
    stored['items'][0]['status'] = 'running'
    batch_review.save(app, stored)
    out = batch_review.handle(app, {'action':'status','id':job['id']})
    assert out['items'][0]['status'] == 'uncertain'
    retry = batch_review.handle(app, {'action':'retry','id':job['id']})
    assert retry['retried'] == 0
    retry = batch_review.handle(app, {'action':'retry','id':job['id'],'allow_uncertain':True})
    assert retry['retried'] == 1
    done = batch_review.handle(app, {'action':'step','id':job['id']})
    assert done['items'][0]['status'] == 'completed' and len(calls) == 1
    stored = batch_review.load(app, job['id'])
    stored['items'][0]['status'] = 'running'
    batch_review.save(app, stored)
    done = batch_review.handle(app, {'action':'status','id':job['id']})
    assert done['items'][0]['status'] == 'completed' and len(calls) == 1


def test_cli_http_end_to_end(batch_project):
    root, _, calls = batch_project
    with app.ThreadedHTTPServer(('127.0.0.1',0),app.RefinerHandler) as server:
        server.project_history_enabled = True
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        def cli(*args):
            return subprocess.run([sys.executable,'-m','beyondeditor.batch_cli','--url',base,'questions',*args],
                                  cwd=Path(__file__).resolve().parents[1], text=True, capture_output=True, timeout=30)
        try:
            result = cli('plan','--project',str(root),'--file','chapters/a.tex','--unit','section','--types','reader')
            assert result.returncode == 0, result.stderr
            assert 'No model request was made' in result.stdout and not calls
            job = result.stdout.split('Job ',1)[1].split(' ',1)[0]
            denied = cli('run',job,'--yes','--max-calls','0')
            assert denied.returncode == 1 and not calls
            result = cli('run',job,'--yes','--max-calls','1')
            assert result.returncode == 0, result.stderr
            assert len(calls) == 1 and 'completed' in result.stdout
        finally:
            server.shutdown()
            thread.join()


def test_edited_source_during_call_discards_response(batch_project, monkeypatch):
    root, _, calls = batch_project
    job = plan(root, file='chapters/a.tex', types=['reader'])
    def mutate(*args, **kwargs):
        calls.append('called')
        (root/'chapters/a.tex').write_text('Changed while generating.')
        return json.dumps({'questions':[{'question':'Is this supported?', 'target_quote':'First synthetic claim'}]})
    monkeypatch.setattr(app, 'call_local_llm', mutate)
    result = batch_review.handle(app, {'action':'step','id':job['id']})
    assert result['items'][0]['status'] == 'stale'
    assert not app.load_state().get('batch_completed')
    assert not app.load_state().get('blocks')


def test_project_change_during_call_does_not_save_other_project(batch_project, monkeypatch, tmp_path):
    root, _, calls = batch_project
    job = plan(root, file='chapters/a.tex', types=['reader'])
    other = tmp_path/'other'
    other.mkdir()
    def switch(*args, **kwargs):
        calls.append('called')
        monkeypatch.setattr(app, 'THESIS_ROOT', other)
        monkeypatch.setattr(app, 'STATE_DIR', tmp_path/'other-state')
        (tmp_path/'other-state').mkdir()
        monkeypatch.setattr(app, 'STATE_FILE', tmp_path/'other-state'/'state.json')
        return json.dumps({'questions':[{'question':'Is this supported?'}]})
    old_state_dir = app.STATE_DIR
    monkeypatch.setattr(app, 'call_local_llm', switch)
    result = batch_review.handle(app, {'action':'step','id':job['id']})
    assert result['items'][0]['status'] == 'stale'
    assert not app.STATE_FILE.exists()
    assert json.loads((old_state_dir/'batch-jobs'/f"{job['id']}.json").read_text())['items'][0]['status'] == 'stale'


def test_bad_model_output_fails_without_heuristic_questions(batch_project, monkeypatch):
    root, _, calls = batch_project
    job = plan(root, file='chapters/a.tex', types=['reader'])
    monkeypatch.setattr(app, 'call_local_llm', lambda *args, **kwargs: 'not JSON')
    result = batch_review.handle(app, {'action':'step','id':job['id']})
    assert result['items'][0]['status'] == 'failed'
    assert not app.load_state().get('blocks')


def test_context_change_and_request_preview(batch_project, monkeypatch):
    root, _, calls = batch_project
    job = plan(root, file='chapters/a.tex', types=['reader'])
    item = job['items'][0]
    preview = batch_review.handle(app, {'action':'preview','id':job['id'],'item':item['id']})
    assert 'First synthetic claim' in preview['messages'][1]['content']
    assert not calls
    monkeypatch.setattr(batch_review, 'DESCRIPTIONS', {**batch_review.DESCRIPTIONS, 'reader':'Changed prompt version'})
    with pytest.raises(ValueError, match='context changed'):
        batch_review.handle(app, {'action':'preview','id':job['id'],'item':item['id']})
    result = batch_review.handle(app, {'action':'step','id':job['id']})
    assert result['items'][0]['status'] == 'stale' and not calls


def test_explanations_are_saved_and_reused_across_grouping(batch_project, monkeypatch):
    root, _, calls = batch_project
    monkeypatch.setattr(app, 'call_local_llm', lambda *args, **kwargs: calls.append(kwargs) or 'The source describes a test [S1].')
    job = batch_review.handle(app, {'action':'plan', 'project':app.repository_id(), 'root':'main.tex',
        'kind':'explain', 'file':'chapters/a.tex', 'unit':'section', 'depth':'Quick', 'question':'What does this claim?'})
    assert job['kind'] == 'explain' and job['planned_calls'] == 1 and not calls
    preview = batch_review.handle(app, {'action':'preview','id':job['id'],'item':job['items'][0]['id']})
    assert preview['packet']['evidence'][0]['file'] == 'chapters/a.tex' and not calls
    done = batch_review.handle(app, {'action':'step','id':job['id']})
    assert done['items'][0]['status'] == 'completed'
    saved_id = done['items'][0]['explanation_id']
    saved = app.explanation_request({'action':'get','project':app.repository_id(),'id':saved_id})
    assert saved['source_status'] == 'current'
    assert saved['item']['content'] == 'The source describes a test [S1].'
    assert len(calls) == 1
    repeat = batch_review.handle(app, {'action':'plan','project':app.repository_id(),'root':'main.tex',
        'kind':'explain','file':'chapters/a.tex','unit':'section','depth':'Quick','question':'What does this claim?'})
    assert repeat['planned_calls'] == 0 and repeat['items'][0]['reused']
    assert len(calls) == 1


def test_graph_build_is_optional_and_local(batch_project, monkeypatch, tmp_path):
    root, _, calls = batch_project
    monkeypatch.setattr(app, '_DATA_BASE', tmp_path/'graph-data')
    result = batch_review.handle(app, {'action':'graph','project':app.repository_id(),'root':'main.tex'})
    assert result['index']['files'] and not calls
    job = plan(root, file='chapters/a.tex', types=['reader'], graph='build-if-needed')
    assert job['graph'] is not None and not calls


def test_cancel_stops_between_requests_and_can_resume(batch_project, monkeypatch):
    root, _, calls = batch_project
    job = plan(root, file='chapters/a.tex', types=['advisor','critic'])
    started, release = threading.Event(), threading.Event()
    def blocking(*args, **kwargs):
        calls.append('called')
        started.set()
        assert release.wait(5)
        return json.dumps({'questions':[{'question':'Is this grounded?', 'target_quote':'First synthetic claim'}]})
    monkeypatch.setattr(app, 'call_local_llm', blocking)
    result = []
    thread = threading.Thread(target=lambda:result.append(batch_review.handle(app, {'action':'step','id':job['id']})))
    thread.start()
    assert started.wait(5)
    assert batch_review.handle(app, {'action':'cancel','id':job['id']})['cancel_requested']
    release.set()
    thread.join(5)
    assert not thread.is_alive()
    assert result[0]['paused'] and [i['status'] for i in result[0]['items']] == ['completed','pending']
    with pytest.raises(ValueError, match='paused'):
        batch_review.handle(app, {'action':'step','id':job['id']})
    resumed = batch_review.handle(app, {'action':'resume','id':job['id']})
    assert not resumed['paused']
    assert batch_review.handle(app, {'action':'step','id':job['id']})['items'][1]['status'] == 'completed'


def test_explanation_stale_if_source_changes_during_call(batch_project, monkeypatch):
    root, _, calls = batch_project
    job = batch_review.handle(app, {'action':'plan','project':app.repository_id(),'root':'main.tex',
        'kind':'explain','file':'chapters/a.tex','unit':'section','depth':'Quick'})
    def change(*args, **kwargs):
        (root/'chapters/a.tex').write_text('Changed while the model was running.')
        return 'A synthetic explanation [S1].'
    monkeypatch.setattr(app, 'call_local_llm', change)
    result = batch_review.handle(app, {'action':'step','id':job['id']})
    assert result['items'][0]['status'] == 'stale'
    assert result['items'][0]['explanation_id']


def test_long_section_is_split_into_visible_paragraph_items(batch_project):
    root, _, calls = batch_project
    (root / 'chapters/a.tex').write_text('\\section{Method}\n' + 'First statement. ' * 150 + '\n\n' + 'Second statement. ' * 150 + '\n')
    job = plan(root, file='chapters/a.tex', kind='explain')
    assert len(job['items']) == 2
    assert all(item['split_from'] and item['grouping'] == 'zoomed' for item in job['items'])
    assert all(item['status'] == 'pending' for item in job['items'])
    assert not calls
