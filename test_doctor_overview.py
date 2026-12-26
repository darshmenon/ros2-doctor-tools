import json

import doctor_overview as o

GRAPH = {'nodes': ['/controller_server'], 'topics': ['/map', '/scan', '/joint_states'], 'services': []}


def fake(code=0, stdout='', stderr=''):
    return lambda cmd, timeout: (code, stdout, stderr)


def check(name, runner, graph=GRAPH):
    return o.check(name, graph, 5, '', finder=lambda n: '/bin/' + n, runner=runner)


def test_environment_defaults():
    assert o.environment({}) == {'distro': None, 'rmw': 'default', 'domain_id': '0'}


def test_a_failed_list_is_unknown_not_empty():
    assert o.graph(runner=fake(code=1))['nodes'] is None
    assert o.graph(runner=fake(stdout='/a\nWARNING: x\n'))['nodes'] == ['/a']


def test_parses_dict_and_list_reports():
    f = [{'level': 'ERROR', 'code': 'X', 'msg': 'm'}]
    assert o.parse_report('noise\n' + json.dumps({'findings': f})) == f
    assert o.parse_report(json.dumps(f)) == f
    assert o.parse_report('not json') is None


def test_worst_level_wins():
    f = [{'level': 'WARN', 'code': 'W'}, {'level': 'ERROR', 'code': 'E'}, {'level': 'ERROR', 'code': 'E'}]
    assert o.summarise(f) == ('ERROR', 'E')
    assert o.summarise([{'level': 'OK', 'code': 'HEALTHY'}])[0] == 'OK'


def test_only_checks_what_is_running():
    assert check('percept_doctor', fake())['status'] == 'SKIPPED'
    report = json.dumps({'findings': [{'level': 'WARN', 'code': 'MAP_STALL'}]})
    assert check('slam_doctor', fake(stdout=report))['status'] == 'WARN'


def test_no_report_is_failed_never_ok():
    r = check('armdoc', fake(code=2, stderr='boom'))
    assert r['status'] == 'FAILED' and 'boom' in r['detail']
    assert check('armdoc', fake(code=None))['status'] == 'FAILED'


def test_missing_doctor_and_unreadable_graph():
    assert o.check('armdoc', GRAPH, 5, '', finder=lambda n: None)['status'] == 'NOT_INSTALLED'
    assert check('armdoc', fake(), {'nodes': None, 'topics': None})['status'] == 'UNKNOWN'


def test_render_and_unsourced_exit(monkeypatch, capsys):
    monkeypatch.delenv('ROS_DISTRO', raising=False)
    assert o.main([]) == 2
    text = o.render({'environment': o.environment({}), 'doctors': [],
                     'graph': {'nodes': None, 'topics': [], 'services': []}})
    assert 'nodes ?' in text and 'topics 0' in text


def test_tools_repos_are_well_formed_and_in_the_readme():
    import pathlib
    import re
    here = pathlib.Path(__file__).parent
    text = (here / 'tools.repos').read_text()
    names = re.findall(r'^  (\S+):$', text, re.M)
    urls = re.findall(r'^    url: (\S+)$', text, re.M)
    assert names and len(names) == len(urls)
    readme = (here / 'README.md').read_text()
    for n, u in zip(names, urls):
        assert u.endswith(f'/{n}.git'), (n, u)
        assert f'github.com/darshmenon/{n}' in readme, f'{n} is in tools.repos but not linked in the README'


def _readme_ci_table():
    import re
    import pathlib
    text = (pathlib.Path(__file__).parent / 'README.md').read_text()
    section = text.split('## ROS 2 versions in CI', 1)[1].split('\n## ', 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if line.startswith('|') and len(cells) == 2 and not set(cells[0]) <= set('-') and cells[0] != 'Tool':
            distros = {d.lower() for d in re.findall(r'Humble|Jazzy|Kilted|Lyrical|Rolling', cells[1])}
            for tool in cells[0].split(','):
                rows[tool.strip()] = distros
    return rows


def _workflow_distros(repo):
    import re
    found = set()
    for wf in sorted(repo.glob('.github/workflows/*.y*ml')):
        for m in re.finditer(r'distro:\s*\[([^\]]*)\]', wf.read_text()):
            found |= {d.strip().strip('\'"') for d in m.group(1).split(',') if d.strip()}
    return found


def test_ci_table_matches_sibling_workflows_when_checked_out():
    """Keeps the README table in step with each tool's own workflow. Siblings that are not checked out next to
    this repo are skipped, so this only has teeth on a machine that has them."""
    import pathlib
    rows = _readme_ci_table()
    assert rows, 'no rows parsed from the CI table'
    root = pathlib.Path(__file__).resolve().parent.parent
    compared = 0
    for tool, listed in rows.items():
        repo = root / tool
        if not (repo / '.github' / 'workflows').is_dir():
            continue
        actual = _workflow_distros(repo)
        assert actual == listed, f'{tool}: README says {sorted(listed)}, workflows build {sorted(actual)}'
        compared += 1
    print(f'compared {compared} of {len(rows)} tools')


def test_diagnostic_statuses_follow_rep_107_levels():
    results = [{'doctor': 'nav2_doctor', 'status': 'ERROR', 'detail': 'TF_FREEZE'},
               {'doctor': 'armdoc', 'status': 'WARN', 'detail': 'NOISY_JOINTS'},
               {'doctor': 'slam_doctor', 'status': 'OK', 'detail': 'no errors or warnings'},
               {'doctor': 'percept_doctor', 'status': 'FAILED', 'detail': 'no report: boom'},
               {'doctor': 'x', 'status': 'SKIPPED', 'detail': 'not running'},
               {'doctor': 'y', 'status': 'NOT_INSTALLED', 'detail': 'pip install y'}]
    out = o.diagnostic_statuses(results, 'robot1')
    assert [(s['name'], s['level']) for s in out] == [
        ('doctor_overview/nav2_doctor', 2), ('doctor_overview/armdoc', 1),
        ('doctor_overview/slam_doctor', 0), ('doctor_overview/percept_doctor', 3)]
    assert all(s['hardware_id'] == 'robot1' for s in out)
    assert out[0]['message'] == 'TF_FREEZE' and out[0]['values'] == [{'key': 'status', 'value': 'ERROR'}]


def test_every_status_a_check_can_return_is_mapped_or_deliberately_skipped():
    for status in ('OK', 'WARN', 'ERROR', 'FAILED', 'UNKNOWN'):
        assert o.diagnostic_statuses([{'doctor': 'd', 'status': status, 'detail': ''}])
    for status in ('SKIPPED', 'NOT_INSTALLED'):
        assert o.diagnostic_statuses([{'doctor': 'd', 'status': status, 'detail': ''}]) == []


# --- ranked causes. Everything below is synthetic: made-up graph and findings, shaped like the doctors' --json ---
SYNTHETIC = {
    'nav2_doctor': {'findings': [
        {'level': 'ERROR', 'code': 'NO_CMD_VEL', 'msg': 'goal active but nothing publishes cmd_vel - controller not producing output'},
        {'level': 'ERROR', 'code': 'SCAN_STALE', 'msg': 'laser scan silent for 6.2s'}]},
    'armdoc': [{'level': 'ERROR', 'code': 'CTRL_INACTIVE', 'msg': 'arm_controller is inactive'}],
    'slam_doctor': {'findings': [
        {'level': 'ERROR', 'code': 'MAP_STALL', 'msg': 'no new free cells for 30s while the robot moves'},
        {'level': 'ERROR', 'code': 'SCAN_STALE', 'msg': 'laser scan silent for 6.1s'}]},
}
SYNTHETIC_GRAPH = {'node': '/controller_server\n', 'topic': '/map\n/scan\n/joint_states\n/cam/image_raw\n', 'service': ''}


def synthetic_runner(cmd, timeout):
    if cmd[0] == 'ros2':
        return 0, SYNTHETIC_GRAPH[cmd[1]], ''
    name = cmd[0].rsplit('/', 1)[-1]
    if name not in SYNTHETIC:
        return 2, '', 'synthetic failure'
    return 1, json.dumps(SYNTHETIC[name]), ''


def synthetic_main(monkeypatch, capsys, *args):
    for key, value in (('ROS_DISTRO', 'humble'), ('ROS_DOMAIN_ID', '0')):
        monkeypatch.setenv(key, value)
    monkeypatch.delenv('RMW_IMPLEMENTATION', raising=False)
    code = o.main(list(args), runner=synthetic_runner, which=lambda n: '/bin/' + n)
    return code, capsys.readouterr().out


def test_causes_are_merged_and_ranked_upstream_first(monkeypatch, capsys):
    code, out = synthetic_main(monkeypatch, capsys, '--json')
    report = json.loads(out)
    assert code == 1
    assert [c['code'] for c in report['causes']] == ['SCAN_STALE', 'CTRL_INACTIVE', 'MAP_STALL', 'NO_CMD_VEL']
    assert report['causes'][0]['doctors'] == ['nav2_doctor', 'slam_doctor']
    assert len(report['causes'][0]['messages']) == 2 and [c['rank'] for c in report['causes']] == [1, 2, 3, 4]


def test_errors_rank_above_warnings_and_an_error_message_leads():
    results = [{'doctor': 'a', 'findings': [{'level': 'WARN', 'code': 'SCAN_NONE', 'msg': 'w'},
                                            {'level': 'WARN', 'code': 'LOG_X', 'msg': 'early'}]},
               {'doctor': 'b', 'findings': [{'level': 'ERROR', 'code': 'LOG_X', 'msg': 'late'}]}]
    out = o.rank_causes(results)
    assert [(c['code'], c['level'], c['layer']) for c in out] == [('LOG_X', 'ERROR', 'symptom'), ('SCAN_NONE', 'WARN', 'input')]
    assert out[0]['messages'] == ['late', 'early']


def test_no_report_is_never_presented_as_healthy():
    failed = [{'doctor': 'armdoc', 'status': 'FAILED', 'detail': ''}]
    assert o.render_causes(failed, []) == ['Probable causes: unknown, no doctor produced a report', 'Not checked: armdoc']


def test_sibling_checkout_is_used_only_when_not_on_path(tmp_path):
    (tmp_path / 'armdoc' / 'armdoc').mkdir(parents=True)
    (tmp_path / 'armdoc' / 'armdoc' / 'cli.py').write_text('')
    assert o.find_doctor('armdoc', str(tmp_path), lambda n: '/bin/armdoc') == ['/bin/armdoc']
    cmd = o.find_doctor('armdoc', str(tmp_path), lambda n: None)
    assert cmd[-2:] == ['-m', 'armdoc.cli'] and cmd[1].startswith(f'PYTHONPATH={tmp_path / "armdoc"}')
    assert 'PYTHONDONTWRITEBYTECODE=1' in cmd
    assert o.find_doctor('slam_doctor', str(tmp_path), lambda n: None) is None
    assert o.find_doctor('armdoc', '', lambda n: None) is None


def test_readme_synthetic_example_is_what_the_code_prints(monkeypatch, capsys):
    import pathlib
    text = (pathlib.Path(__file__).parent / 'README.md').read_text()
    block = text.split('### Ranked causes', 1)[1].split('```\n', 2)[1]
    assert synthetic_main(monkeypatch, capsys)[1] == block
