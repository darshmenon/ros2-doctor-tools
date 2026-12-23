# Shared doctor JSON schema (version 1)

Every doctor CLI (armdoc, nav2_doctor, slam_doctor, slam_score, trajlens, vslam_preflight,
mobile_manip_doctor, percept_doctor, mjcf_doctor, forcetrace) can emit one JSON object with
the fields below. Each tool keeps its own older `--json` output; the shared fields are either
added next to the old keys (tools whose output was already a JSON object) or printed by an
opt-in flag (tools whose output was a bare list).

```json
{
  "schema_version": 1,
  "tool": "nav2_doctor",
  "version": "0.8.1",
  "status": "ok | warn | error",
  "exit_code": 0,
  "findings": [
    {"code": "SCAN_STALE", "severity": "info | warn | error", "message": "...", "evidence": {}}
  ]
}
```

| field | meaning |
| --- | --- |
| `schema_version` | integer, bumped only when a field below is renamed or removed; adding fields does not bump it |
| `tool` | CLI name |
| `version` | the tool's own version string |
| `status` | `error` if any finding has severity `error`, else `warn` if any has `warn`, else `ok` |
| `exit_code` | the exit code the process returns for this run: `0` no errors, `1` at least one error finding, `2` the tool could not run (bad input, missing dependency) |
| `findings[].code` | stable UPPER_SNAKE code |
| `findings[].severity` | lowercase `info`, `warn` or `error` (tool levels `OK` and `SKIP` map to `info`) |
| `findings[].message` | one human line |
| `findings[].evidence` | object with the numbers behind the finding, `{}` when the tool has none |

Tool-specific keys (`level`, `msg`, `hint`, `ok`, `summary`, metrics, ...) stay where they were.
Findings that already existed as objects keep their old keys and gain `severity`, `message`
and `evidence` beside them.

## Where each tool emits it

| tool | old output (unchanged) | shared fields |
| --- | --- | --- |
| armdoc | `--json`: list of `{schema, level, code, msg}` | `--json-envelope` prints the object |
| nav2_doctor | `--json`: object with `time, ns, ok, findings` | added to the same object |
| slam_doctor | `--json`: object with `time, ns, ok, summary, findings` | added to the same object |
| slam_score | `--json`: flat metrics object plus `verdict` | added to the same object; `findings` is derived from the verdict and limits |
| trajlens | `analyze --json FILE`: metrics plus `findings` | added to the same file; `findings` entries gain `severity`, `evidence` |
| vslam_preflight | `--json`: `{findings: [{level, code, message}]}` | added to the same object |
| mobile_manip_doctor | `--json`: list of finding dicts | `--json-envelope` prints the object |
| percept_doctor | `--json`: object with `time, ns, ok, findings` | added to the same object |
| mjcf_doctor | `--json`: list of `{level, code, msg}` | `--json-envelope` prints the object |
| forcetrace | `analyze --json PATH`: metrics | added to the same object; `findings` derived from the verdict |

## Known differences

- trajlens `analyze` returns exit 0 even when findings are errors unless `--strict` is given (`--strict` also fails on warnings, so `status` `warn` can come with `exit_code` 1);
  `exit_code` in the JSON is the real process exit code, so `status` can be `error` with
  `exit_code` 0. forcetrace never exits non-zero for a bad verdict either.
- trajlens multi-file `--json` (compare/batch, a dict keyed by file path) and forcetrace
  `compare --json` (dict keyed by run name) have no room for top-level keys without
  colliding with file or run names, so they are not wrapped.
- Errors printed before the JSON can be produced (exit code 2) emit no JSON.

Each package carries a copy of the same ~40-line helper (`_doctor_json.py`) so that none of
them depends on another.
