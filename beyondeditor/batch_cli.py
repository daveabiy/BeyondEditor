# SPDX-License-Identifier: AGPL-3.0-or-later
"""Plan and run passage question batches against a local BeyondEditor server."""
from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


class Client:
    def __init__(self, base):
        u = urllib.parse.urlsplit(base)
        try:
            local = u.hostname == "localhost" or ipaddress.ip_address(u.hostname).is_loopback
        except ValueError:
            local = False
        if u.scheme != "http" or not local or u.username or u.password or u.path not in ("", "/") or u.query or u.fragment:
            raise ValueError("The server URL must be a local HTTP origin, for example http://127.0.0.1:8765.")
        self.base = f"http://{u.netloc}"
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(self, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, headers={"Content-Type":"application/json", "Origin":self.base})
        try:
            with self.opener.open(request, timeout=900 if body and body.get("action") == "step" else 30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            try:
                info = json.load(error)
                message = info.get("error") or f"HTTP {error.code}"
            except (ValueError, OSError):
                message = f"HTTP {error.code}"
            raise ValueError(str(message)) from error
        except (OSError, ValueError) as error:
            raise ValueError("Cannot reach the local BeyondEditor server. Start BeyondEditor for this project and check --url.") from error


def display(job):
    print(f"Job {job['id']} · {job.get('kind','questions')} · {job['unit']} · {job['provider']} / {job['model']}")
    print(f"Endpoint host {job['endpoint']} · root {job['root']}")
    print(f"{job['planned_calls']} calls remaining · estimated input {job['estimated_input']} tokens · reserved output {job['reserved_output']} tokens")
    if any(t in ('holistic', 'section_arc', 'thesis_holistic') for t in job['types']):
        print('Broader review can include related thesis excerpts, chapter notes and saved answers.')
    if job.get('graph'):
        print('Local knowledge graph built or reused. Batch Explain uses its existing source-scoped grounding.')
    if job['provider'] == 'chatgpt':
        print('ChatGPT plan usage cannot enforce the displayed output-token reservation.')
    for warning in job['missing']:
        print(f"Missing include · {warning['file']} · {warning['include']}")
    for item in job['items']:
        print(f"{item['status']:11} {item['id']} {item['file']}:{item['start_line']}-{item['end_line']} · {item['section']} · {item['type']}" + (' · source excerpt truncated' if item.get('truncated') else '') + (' · split from long section' if item.get('split_from') else ''))


def main(argv=None):
    values = list(sys.argv[1:] if argv is None else argv)
    kind = "questions"
    position = 2 if len(values) > 2 and values[0] == "--url" else 0
    if len(values) > position and values[position] in ("questions", "explain"):
        kind = values.pop(position)
    if len(values) > position + 1 and values[position:position+2] == ["graph", "build"]:
        values.pop(position+1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8765', help='Local BeyondEditor server origin')
    sub = parser.add_subparsers(dest='operation', required=True)
    sub.add_parser('types', help='List built-in review types')
    graph = sub.add_parser('graph', help='Build the local knowledge graph')
    graph.add_argument('--project', type=Path, required=True)
    graph.add_argument('--root', default='main.tex')
    graph.add_argument('--rebuild', action='store_true')
    plan = sub.add_parser('plan', help='Create a plan without calling a model')
    plan.add_argument('--project', type=Path, required=True)
    plan.add_argument('--root', default='main.tex')
    plan.add_argument('--scope', choices=('thesis',), default='thesis')
    plan.add_argument('--file')
    plan.add_argument('--section')
    plan.add_argument('--line', type=int)
    plan.add_argument('--block-id')
    plan.add_argument('--unit', choices=('section','passage','paragraph'), default='section')
    plan.add_argument('--types', default='all', help='Comma-separated question types')
    plan.add_argument('--prompt', default='', help='Instructions for personalized review')
    plan.add_argument('--depth', choices=('Quick','Intuitive','Mathematical','Deep','Research-level'), default='Mathematical')
    plan.add_argument('--question', default='', help='Optional explanation emphasis')
    plan.add_argument('--graph', choices=('none','build-if-needed'), default='none', help='Optionally build the local graph')
    for op in ('status', 'run', 'resume', 'cancel', 'retry', 'preview'):
        command = sub.add_parser(op)
        command.add_argument('id', nargs='?' if op in ('run','resume') else None)
        if op in ('run','resume'):
            command.add_argument('--plan', dest='plan_id')
        if op == 'preview':
            command.add_argument('item', help='Item ID shown by plan or status')
        if op == 'retry':
            command.add_argument('--uncertain', action='store_true', help='Retry uncertain items after checking Review')
        if op in ('run','resume'):
            command.add_argument('--yes', action='store_true', help='Run the displayed plan without an interactive prompt')
            command.add_argument('--max-calls', type=int)
            command.add_argument('--max-output-tokens', type=int)
            command.add_argument('--allow-chatgpt', action='store_true', help='Confirm ChatGPT plan usage')
    args = parser.parse_args(values)
    try:
        client = Client(args.url)
        if args.operation == 'types':
            result = client.request('/api/batch', {'action':'types'})
            for key, desc in result['types'].items():
                print(key + ' · ' + desc)
            return 0
        if args.operation in ('plan', 'graph'):
            project = client.request('/api/project')
            if Path(project['project_path']).resolve() != args.project.expanduser().resolve():
                raise ValueError('The running BeyondEditor server has a different project open.')
            structure = client.request('/api/structure')
            if args.operation == 'graph':
                result = client.request('/api/batch', {'action':'graph','project':structure['repository_id'], 'root':args.root, 'rebuild':args.rebuild})
                print(json.dumps(result, indent=2, ensure_ascii=False))
                return 0
            job = client.request('/api/batch', {'action':'plan', 'project':structure['repository_id'], 'kind':kind,
                'depth':args.depth, 'question':args.question, 'graph':args.graph,
                'root':args.root, 'file':args.file, 'section':args.section, 'line':args.line, 'block_id':args.block_id,
                'unit':args.unit, 'types':[t.strip() for t in args.types.split(',') if t.strip()], 'prompt':args.prompt})
            display(job)
            print('No model request was made. Run this job with:')
            print(f"  .venv/bin/python -m beyondeditor.batch_cli --url {client.base} run {job['id']}")
            return 0
        if args.operation == 'cancel':
            result = client.request('/api/batch', {'action':'cancel','id':args.id})
            print(result['message'])
            return 0
        if args.operation == 'preview':
            result = client.request('/api/batch', {'action':'preview','id':args.id,'item':args.item})
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        if args.operation == 'retry':
            job = client.request('/api/batch', {'action':'retry','id':args.id,'allow_uncertain':args.uncertain})
            display(job)
            print('Items reset:', job['retried'])
            return 0
        job_id = (args.id or args.plan_id) if args.operation in ('run','resume') else args.id
        if not job_id:
            raise ValueError('Specify a job ID or --plan JOB_ID.')
        job = client.request('/api/batch', {'action':'status','id':job_id})
        display(job)
        if args.operation == 'status':
            return 0
        if job.get('paused') and args.operation != 'resume':
            raise ValueError('This job is paused. Use resume to continue.')
        if args.max_calls is not None and (args.max_calls < 0 or job['planned_calls'] > args.max_calls):
            raise ValueError('The plan exceeds --max-calls.')
        if args.max_output_tokens is not None and (args.max_output_tokens < 0 or job['provider'] == 'chatgpt' or job['reserved_output'] > args.max_output_tokens):
            raise ValueError('The output limit cannot be enforced or the plan exceeds --max-output-tokens.')
        if job['provider'] == 'chatgpt' and not args.allow_chatgpt:
            raise ValueError('ChatGPT usage requires --allow-chatgpt. Its output token cap is not enforceable.')
        if any(item['status'] in ('running','uncertain') for item in job['items']):
            raise ValueError('An earlier request may still be running or uncertain. Check status and Review before continuing.')
        if not job['planned_calls']:
            return 1 if any(i['status'] in ('failed','stale','oversized','uncertain') for i in job['items']) else 0
        if not args.yes:
            if not sys.stdin.isatty() or input('Run this plan? [y/N] ').strip().lower() not in ('y','yes'):
                print('Not started.')
                return 1
        if args.operation == 'resume':
            job = client.request('/api/batch', {'action':'resume','id':job_id})
        while any(item['status'] == 'pending' for item in job['items']) and not job.get('paused'):
            job = client.request('/api/batch', {'action':'step','id':job_id,'allow_chatgpt':args.allow_chatgpt})
            print('Completed:', sum(i['status']=='completed' for i in job['items']), '/', len(job['items']), flush=True)
        display(job)
        if job.get('paused'):
            print('Job paused. Use resume to continue.')
            return 1
        return 1 if any(i['status'] in ('failed','stale','oversized','uncertain') for i in job['items']) else 0
    except KeyboardInterrupt:
        print('\nStopped waiting. A request already sent may still finish. Check job status before retrying.', file=sys.stderr)
        return 130
    except (ValueError, KeyError) as error:
        print(f'Batch error: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
