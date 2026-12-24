#!/usr/bin/env python3
"""Check a RUA Leaderboard submission folder and print its scores. Needs Python 3.9+ and numpy.

usage: python check.py FOLDER [CSV]      (the folder described in SUBMIT.md)
Exit code 0 when the folder is ready to upload. It then also writes CSV, the file your pull request adds.
"""
import collections
import json
import math
import os
import re
import sys

import numpy as np

SUITES = {"spatial": "LIBERO-Spatial", "object": "LIBERO-Object", "goal": "LIBERO-Goal", "long": "LIBERO-Long"}
TASKS, INITS = 10, 50
SAMPLES = [f"{s}-{t:02d}-{i:02d}" for s in SUITES for t in range(TASKS) for i in range(INITS)]
REQUIRED = {
    "agent": ("name", "params", "interface"),
    "protocol": ("max_steps", "sampling", "trained_on_eval_init_states"),
    "software": ("libero", "robosuite", "mujoco"),
}
INTERFACES = ("json", "code", "mcp")
EVALUATION = ("gpus", "hours", "code", "notes")  # all optional
SHOW = 5  # examples printed per kind of problem

errors, warnings = collections.defaultdict(list), collections.defaultdict(list)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def is_step(x):
    """A step count: an integer from 0 (True and False are not counts)."""
    return type(x) is int and x >= 0


def is_text(x):
    return isinstance(x, str) and bool(x.strip())


def check_evaluation(run):
    """Check what may be left out: how the run was made. Only what is given has to be right."""
    for name, version in (run.get("software") if isinstance(run.get("software"), dict) else {}).items():
        if version not in (None, "", {}) and not is_text(version):
            errors['submission.json: a version in "software" must be text, e.g. "2.8.0"'].append(f"{name}: {version!r}")
    e = run.get("evaluation")
    if e is None:
        return
    if not isinstance(e, dict):
        errors["submission.json: must be an object with fields"].append("evaluation")
        return
    unknown = [k for k in e if k not in EVALUATION]
    if unknown:
        warnings[f"submission.json: evaluation has only {', '.join(EVALUATION)}; the rest is not shown"] += unknown
    gpus = e.get("gpus")
    if gpus is not None and not (objects(gpus) and gpus and all(is_text(g.get("model")) and is_step(g.get("count")) and g["count"] for g in gpus)):
        errors['submission.json: evaluation.gpus must be a list like [{"model": "NVIDIA A100 80GB", "count": 8}]'].append(repr(gpus))
    hours = e.get("hours")
    if hours is not None and not (type(hours) in (int, float) and math.isfinite(hours) and hours > 0):
        errors["submission.json: evaluation.hours must be a number above 0"].append(repr(hours))
    code = e.get("code")
    if code is not None:
        repo, commit = (code.get("repo"), code.get("commit")) if isinstance(code, dict) else (None, None)
        if not is_text(repo) or not re.fullmatch(r"https://[^/\s]+/[^\s?#]+", repo) or re.search(r"/(tree|blob|commit)/", repo):
            errors["submission.json: evaluation.code.repo must be the repository's https address, without a branch"].append(repr(repo))
        if not is_text(commit) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
            errors["submission.json: evaluation.code.commit must be the full hash (git rev-parse HEAD)"].append(repr(commit))
    if e.get("notes") is not None and not isinstance(e["notes"], str):
        errors["submission.json: evaluation.notes must be text"].append(repr(e["notes"]))


def check_run(root):
    """Check submission.json. Returns the step limit of each suite, {} if it gives none we can use."""
    try:
        run = load(f"{root}/submission.json")
    except (OSError, ValueError) as e:
        errors["submission.json cannot be read"].append(str(e))
        return {}
    if not isinstance(run, dict):
        errors["submission.json: must be a JSON object"].append(type(run).__name__)
        return {}
    if run.get("benchmark") != "libero":
        errors['submission.json: "benchmark" must be "libero"'].append(repr(run.get("benchmark")))
    check_evaluation(run)
    parts = {}
    for part, keys in REQUIRED.items():
        parts[part] = run.get(part) or {}
        if not isinstance(parts[part], dict):
            errors["submission.json: must be an object with fields"].append(part)
            parts[part] = {}
            continue
        for k in keys:
            if parts[part].get(k) in (None, "", {}):
                errors["submission.json: missing field"].append(f"{part}.{k}")
    kind = parts["agent"].get("interface")
    if kind and kind not in INTERFACES:
        errors[f"submission.json: agent.interface must be one of {', '.join(INTERFACES)}"].append(repr(kind))
    trained = parts["protocol"].get("trained_on_eval_init_states")
    if trained not in (None, "", {}) and not isinstance(trained, bool):
        errors["submission.json: protocol.trained_on_eval_init_states must be true or false"].append(repr(trained))
    limits = parts["protocol"].get("max_steps")
    if limits in (None, "", {}):
        return {}
    if not isinstance(limits, dict) or not all(is_step(limits.get(s)) and limits[s] for s in SUITES):
        errors[f"submission.json: protocol.max_steps needs a step limit for each of {', '.join(SUITES)}"].append(repr(limits))
        return {}
    return limits


def check_results(root, limits):
    rows = {}
    try:
        with open(f"{root}/results.jsonl", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, ValueError) as e:
        errors["results.jsonl cannot be read"].append(str(e))
        return rows
    known = set(SAMPLES)
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
            s = r["sample"]
        except (ValueError, KeyError, TypeError):
            errors['results.jsonl: not a JSON object with a "sample"'].append(f"line {n}")
            continue
        if not isinstance(s, str) or s not in known:
            errors["results.jsonl: unknown sample (expected e.g. spatial-00-07)"].append(str(s))
        elif s in rows:
            errors["results.jsonl: sample listed twice"].append(s)
        elif not isinstance(r.get("success"), bool) or not is_step(r.get("steps")):
            errors['results.jsonl: needs "success" (true/false) and "steps" (integer)'].append(s)
        else:
            rows[s] = r
            limit = limits.get(s.split("-")[0])
            if limit and r["steps"] > limit:
                errors["results.jsonl: more steps than protocol.max_steps allows"].append(f"{s}: {r['steps']} of {limit}")
    return rows


def objects(x):
    """Whether x is a list of JSON objects."""
    return isinstance(x, list) and all(isinstance(y, dict) for y in x)


def check_image(root, x, where):
    path = x.get("path")
    if not path:
        warnings["traces: camera image without a file (the site then shows the text only)"].append(where)
    elif not isinstance(path, str) or os.path.isabs(path) or ".." in path.split("/"):
        errors["traces: image path must be relative to the folder and stay inside it"].append(f"{where}: {path}")
    elif not os.path.isfile(f"{root}/{path}"):
        errors["traces: image file missing"].append(f"{where}: {path}")


def check_trace(root, s, steps):
    try:
        trace = load(f"{root}/traces/{s}.json")
        turns = trace["turns"]
    except FileNotFoundError:
        errors["traces/<sample>.json missing"].append(s)
        return
    except (OSError, ValueError, KeyError, TypeError) as e:
        errors['traces: not a JSON object with "turns"'].append(f"{s} ({type(e).__name__})")
        return
    if trace.get("sample") != s:
        errors['traces: "sample" does not match the file name'].append(f"{s}: {trace.get('sample')!r}")
    if not isinstance(trace.get("instruction"), str) or not trace["instruction"].strip():
        errors['traces: needs the task\'s "instruction"'].append(s)
    if not isinstance(turns, list):
        errors['traces: "turns" must be a list'].append(f"{s}: {type(turns).__name__}")
        return
    if not turns and steps:
        errors["traces: no turns, but the rollout ran steps"].append(f"{s}: {steps} steps")
    at = 0
    for i, t in enumerate(turns):
        where = f"{s} turn {i}"
        if not isinstance(t, dict) or not objects(t.get("input")) or not isinstance(t.get("output"), str):
            errors['traces: a turn needs "input" (list of objects) and "output" (text)'].append(where)
            continue
        calls = t.get("calls") or []
        if not objects(calls) or not all(objects(c.get("images") or []) for c in calls):
            errors['traces: "calls", and the "images" of a call, must be lists of objects'].append(where)
            continue
        for x in t["input"] + [x for c in calls for x in c.get("images") or []]:
            if x.get("type") != "text":
                check_image(root, x, where)
        for c in calls:
            if not c.get("name"):
                errors['traces: a call needs a "name"'].append(where)
            if c.get("steps") is None:
                continue
            if not isinstance(c["steps"], list) or len(c["steps"]) != 2 or not all(map(is_step, c["steps"])):
                errors['traces: call "steps" must be two integers, [first, last]'].append(f"{where}: {c['steps']!r}")
                continue
            a, b = c["steps"]
            if not at <= a <= b <= steps:
                errors['traces: call "steps" out of order or past the end'].append(f"{where}: [{a}, {b}] of {steps}")
            else:
                at = b


def check_states(root, s, steps):
    try:
        with np.load(f"{root}/states/{s}.npz") as z:
            missing = [k for k in ("states", "body_pos", "body_quat") if k not in z]
            if missing:
                errors["states: array missing"].append(f"{s}: {', '.join(missing)}")
                return
            x, pos, quat = z["states"], z["body_pos"], z["body_quat"]
    except FileNotFoundError:
        errors["states/<sample>.npz missing"].append(s)
        return
    except Exception as e:  # noqa: BLE001  (a damaged zip raises many kinds)
        errors["states: cannot be read"].append(f"{s} ({type(e).__name__})")
        return
    if pos.ndim != 2 or pos.shape[1] != 3 or quat.shape != (len(pos), 4) or not len(pos):
        errors["states: body_pos and body_quat need one row per body, of 3 and 4 numbers"].append(f"{s}: {pos.shape} and {quat.shape}")
    elif pos.dtype.kind != "f" or quat.dtype.kind != "f" or not (np.isfinite(pos).all() and np.isfinite(quat).all()):
        errors["states: body_pos and body_quat must be finite floats"].append(s)
    if x.ndim != 2 or len(x) != steps + 1:
        errors["states: needs steps + 1 rows (the start, then one per control step)"].append(f"{s}: {x.shape} for {steps} steps")
    elif x.shape[1] < 3:
        errors["states: a row is the whole flattened state (time, positions, velocities)"].append(f"{s}: {x.shape[1]} columns")
    elif x.dtype != np.float64:
        errors["states: must be float64"].append(f"{s}: {x.dtype}")
    elif not np.isfinite(x).all():
        errors["states: NaN or infinity"].append(s)
    elif steps and not (np.diff(x[:, 0]) > 0).all():
        errors["states: simulator time (column 0) must increase"].append(s)


def report(kind, found):
    for what, where in found.items():
        more = f", … {len(where) - SHOW} more" if len(where) > SHOW else ""
        print(f"{kind}  {what}  [{len(where)}]\n       {', '.join(where[:SHOW])}{more}")


def one(x):
    """One decimal, halves up, as the site rounds."""
    return f"{int(x * 10 + 0.5) / 10:5.1f}"


def main():
    if len(sys.argv) not in (2, 3) or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    root = sys.argv[1].rstrip("/")
    rows = check_results(root, check_run(root))
    missing = [s for s in SAMPLES if s not in rows]
    if missing:
        errors["results.jsonl: sample missing (count a crashed rollout as a failure)"] += missing
    for s, r in rows.items():
        check_trace(root, s, r["steps"])
        check_states(root, s, r["steps"])

    report("WARN ", warnings)
    report("ERROR", errors)
    rates = []
    for s, name in SUITES.items():
        got = [r["success"] for k, r in rows.items() if k.startswith(f"{s}-")]
        rates.append(100 * sum(got) / len(got) if got else 0)
        print(f"{name:<16}{one(rates[-1])}   {sum(got)} / {len(got)}")
    print(f"{'Average':<16}{one(sum(rates) / len(rates))}   {sum(r['success'] for r in rows.values())} / {len(rows)}")
    print("NOT READY: fix the errors above" if errors else "READY to upload")
    if len(sys.argv) == 3 and not errors:
        with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
            f.write("sample,success\n" + "".join(f"{s},{rows[s]['success']:d}\n" for s in SAMPLES))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
