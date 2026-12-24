# Submit LIBERO results

[`SUBMIT.md`](../../SUBMIT.md) has the three steps and the files every benchmark shares. Read it first; this page adds what is particular to [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO).

## Samples

A **sample** is `<suite>-<task>-<init state>`, e.g. `spatial-00-07`. There are 2,000: 4 suites × 10 tasks × 50 init states.

- Suites are `spatial`, `object`, `goal` and `long` (`libero_10`).
- Each has tasks `00`-`09`, in LIBERO's default order, and init states `00`-`49` from LIBERO's own init-state files.
- A crash or timeout is a failure: keep the line in `results.jsonl`, with the steps it ran.

[`example/libero/`](../../example/libero) has two real samples of TurboRUA-SFT, one success and one failure. That run saved no camera images, so there is no `images/`.

## submission.json

Besides the [shared fields](../../SUBMIT.md#submissionjson):

| Field | |
|---|---|
| `protocol.max_steps` | step limit per suite |
| `protocol.trained_on_eval_init_states` | `true` if training used any of the 2,000 evaluation init states, else `false` |
| `software` | versions of `libero`, `robosuite` and `mujoco` |

```json
{
  "benchmark": "libero",
  "agent": {"name": "My-Agent", "params": "4B", "interface": "json", "links": {"paper": "...", "code": "...", "model": "..."}},
  "protocol": {
    "max_steps": {"spatial": 220, "object": 280, "goal": 300, "long": 520},
    "sampling": {"temperature": 1.0, "top_p": 0.95, "seed": 64},
    "trained_on_eval_init_states": false
  },
  "software": {"libero": "0.1.0", "robosuite": "1.4.0", "mujoco": "3.2.3"},
  "evaluation": {
    "gpus": [{"model": "NVIDIA A100 80GB", "count": 8}],
    "latency": {"seconds_per_action": 1.8, "hardware": "1 x NVIDIA A100 80GB, 8 rollouts at a time"}
  }
}
```

## results.jsonl

```json
{"sample": "spatial-00-07", "success": true, "steps": 113, "turns": 9, "output_tokens": 6575, "end_reason": "success"}
```

`success`: the task's goal, as LIBERO's `check_success` reports it, held at some step within the step limit.

## states

Record them while the rollout runs:

```python
# after env.set_init_state(...) and any settling steps
sim = env.sim
states = [sim.get_state().flatten()]
body_pos, body_quat = sim.model.body_pos.copy(), sim.model.body_quat.copy()

# after every env.step(...)
states.append(sim.get_state().flatten())

# at the end
np.savez_compressed(f"states/{sample}.npz", states=states, body_pos=body_pos, body_quat=body_quat)
```

`states` is float64 with `steps + 1` rows. A full run takes about 200 MB.

**Already ran without recording?** Replay your logged low-level actions on the machine that ran them and record then. On another machine contacts can drift.

## How we verify success

We run LIBERO's success check on your recorded states and compare it with `results.jsonl`.
