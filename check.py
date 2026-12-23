#!/usr/bin/env python3
"""Check a RUA Leaderboard submission folder and print its scores. Needs Python 3.9+ and numpy.

usage: python check.py FOLDER            (the folder described in SUBMIT.md)
Exit code 0 when the folder is ready to upload.
"""
import collections
import json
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
SHOW = 5  # examples printed per kind of problem

errors, warnings = collections.defaultdict(list), collections.defaultdict(list)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_run(root):
    try:
        run = load(f"{root}/submission.json")
    except (OSError, ValueError) as e:
        errors["submission.json cannot be read"].append(str(e))
        return
    if run.get("benchmark") != "libero":
        errors['submission.json: "benchmark" must be "libero"'].append(repr(run.get("benchmark")))
    for part, keys in REQUIRED.items():
        for k in keys:
            if (run.get(part) or {}).get(k) in (None, "", {}):
                errors["submission.json: missing field"].append(f"{part}.{k}")
    kind = (run.get("agent") or {}).get("interface")
    if kind and kind not in INTERFACES:
        errors[f"submission.json: agent.interface must be one of {', '.join(INTERFACES)}"].append(repr(kind))


def check_results(root):
    rows = {}
    try:
        lines = open(f"{root}/results.jsonl", encoding="utf-8").read().splitlines()
    except OSError as e:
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
        if s not in known:
            errors["results.jsonl: unknown sample (expected e.g. spatial-00-07)"].append(str(s))
        elif s in rows:
            errors["results.jsonl: sample listed twice"].append(s)
        elif not isinstance(r.get("success"), bool) or type(r.get("steps")) is not int or r["steps"] < 0:
            errors['results.jsonl: needs "success" (true/false) and "steps" (integer)'].append(s)
        else:
            rows[s] = r
    return rows


def check_trace(root, s, steps):
    try:
        turns = load(f"{root}/traces/{s}.json")["turns"]
    except FileNotFoundError:
        errors["traces/<sample>.json missing"].append(s)
        return
    except (ValueError, KeyError, TypeError) as e:
        errors['traces: not a JSON object with "turns"'].append(f"{s} ({type(e).__name__})")
        return
    at = 0
    for i, t in enumerate(turns):
        where = f"{s} turn {i}"
        if not isinstance(t.get("input"), list) or not isinstance(t.get("output"), str):
            errors['traces: a turn needs "input" (list) and "output" (text)'].append(where)
            continue
        items = t["input"] + [x for c in t.get("calls") or [] for x in c.get("images") or []]
        for x in items:
            if x.get("type") != "text":
                if not x.get("path"):
                    warnings["traces: camera image without a file (the site then shows the text only)"].append(where)
                elif not os.path.isfile(f"{root}/{x['path']}"):
                    errors["traces: image file missing"].append(f"{where}: {x['path']}")
        for c in t.get("calls") or []:
            if not c.get("name"):
                errors['traces: a call needs a "name"'].append(where)
            if c.get("steps") is None:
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
            x = z["states"]
    except FileNotFoundError:
        errors["states/<sample>.npz missing"].append(s)
        return
    except Exception as e:  # noqa: BLE001  (a damaged zip raises many kinds)
        errors["states: cannot be read"].append(f"{s} ({type(e).__name__})")
        return
    if x.ndim != 2 or len(x) != steps + 1:
        errors["states: needs steps + 1 rows (the start, then one per control step)"].append(f"{s}: {x.shape} for {steps} steps")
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
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    root = sys.argv[1].rstrip("/")
    check_run(root)
    rows = check_results(root)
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
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
