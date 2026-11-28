#!/usr/bin/env python3
"""One-screen ROS 2 overview: environment, live graph, installed doctors and a health line for each.

Read-only. It runs `ros2 ... list` and the doctors, which only subscribe and query. Standard library only.
(Not related to `ros2 doctor`, which checks the ROS installation itself.)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

# name -> (test for "is there something to check?", what it needs)
DOCTORS = {
    'nav2_doctor': (lambda g: any(n.endswith('/controller_server') for n in g['nodes']), 'a Nav2 controller_server'),
    'armdoc': (lambda g: any(t.endswith('joint_states') for t in g['topics']), 'a joint_states topic'),
    'slam_doctor': (lambda g: any(t == '/map' or t.endswith('/map') for t in g['topics']), 'a map topic'),
    'percept_doctor': (lambda g: any(t.endswith(('/image_raw', '/points', '/camera_info')) for t in g['topics']),
                       'camera or point cloud topics'),
}


def run(cmd, timeout):
    """(exit code, stdout, stderr). Never raises."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return None, '', f'no answer in {timeout:g} s'
    except OSError as e:
        return None, '', str(e)


def environment(env=os.environ):
    return {'distro': env.get('ROS_DISTRO') or None,
            'rmw': env.get('RMW_IMPLEMENTATION') or 'default',
            'domain_id': env.get('ROS_DOMAIN_ID') or '0'}


def graph(runner=run, timeout=15.0):
    """Node, topic and service names. A list that could not be read is None, not empty."""
    out = {}
    for kind in ('node', 'topic', 'service'):
        code, stdout, _ = runner(['ros2', kind, 'list'], timeout)
        out[kind + 's'] = [x.strip() for x in stdout.splitlines() if x.startswith('/')] if code == 0 else None
    return out


def parse_report(stdout):
    """Findings from a doctor's --json output (the last report line). Accepts a dict or a bare list."""
    for line in reversed(stdout.splitlines()):
        try:
            data = json.loads(line)
        except ValueError:
            continue
        findings = data.get('findings') if isinstance(data, dict) else data
        if isinstance(findings, list) and all(isinstance(f, dict) and 'level' in f for f in findings):
            return findings
    return None


def summarise(findings):
    """(status, text): the worst level first, with the codes behind it."""
    for level in ('ERROR', 'WARN'):
        codes = [f.get('code', '?') for f in findings if f['level'] == level]
        if codes:
            return level, ', '.join(dict.fromkeys(codes))
    return 'OK', 'no errors or warnings'


def check(name, live_graph, seconds, ns, finder=shutil.which, runner=run):
    exe = finder(name)
    if not exe:
        return {'doctor': name, 'status': 'NOT_INSTALLED', 'detail': f'pip install or build {name}'}
    applies, needs = DOCTORS[name]
    if live_graph['nodes'] is None or live_graph['topics'] is None:
        return {'doctor': name, 'status': 'UNKNOWN', 'detail': 'could not read the ROS graph'}
    if not applies(live_graph):
        return {'doctor': name, 'status': 'SKIPPED', 'detail': f'not running: needs {needs}'}
    cmd = [exe, '--once', f'{seconds:g}', '--json'] + (['--ns', ns] if ns else [])
    code, stdout, stderr = runner(cmd, seconds + 20)
    findings = parse_report(stdout)
    if findings is None:
        lines = (stderr or stdout).strip().splitlines()
        reason = lines[-1] if lines else f'exit code {code}'
        return {'doctor': name, 'status': 'FAILED', 'detail': f'no report: {reason}'}
    status, detail = summarise(findings)
    return {'doctor': name, 'status': status, 'detail': detail}


def render(report):
    e, g = report['environment'], report['graph']
    count = {k: '?' if v is None else len(v) for k, v in g.items()}
    lines = [f"ROS 2 {e['distro'] or '(not sourced)'} | rmw {e['rmw']} | domain {e['domain_id']}",
             f"nodes {count['nodes']} | topics {count['topics']} | services {count['services']}", '']
    lines += [f"{r['doctor']:16} {r['status']:14} {r['detail']}" for r in report['doctors']]
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='doctor_overview', description=__doc__.splitlines()[0])
    ap.add_argument('--seconds', type=float, default=10.0, help='how long each doctor watches (default 10)')
    ap.add_argument('--ns', default='', help='robot namespace, passed to each doctor')
    ap.add_argument('--no-health', action='store_true', help='environment and graph only')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    env = environment()
    if not env['distro'] or not shutil.which('ros2'):
        print('ROS 2 is not sourced: run `source /opt/ros/<distro>/setup.bash` first', file=sys.stderr)
        return 2
    live = graph()
    results = []
    if not a.no_health:
        with ThreadPoolExecutor(len(DOCTORS)) as pool:      # in parallel: each one only watches
            results = list(pool.map(lambda n: check(n, live, a.seconds, a.ns), DOCTORS))
    report = {'environment': env, 'graph': live, 'doctors': results}
    print(json.dumps(report) if a.json else render(report))
    if any(r['status'] == 'ERROR' for r in results):
        return 1
    # a check that could not be done must not pass as healthy
    if live['nodes'] is None or any(r['status'] in ('FAILED', 'UNKNOWN') for r in results):
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
