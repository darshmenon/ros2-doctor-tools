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
