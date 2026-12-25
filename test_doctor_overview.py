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
