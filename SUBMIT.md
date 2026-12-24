# Submit results

Three steps: put your run in one folder, upload it to Hugging Face, open a pull request with the scores. We verify it and add it to the board.

The full rollouts stay in your dataset, and the leaderboard site shows them. This repository only records which samples passed.

**Using a coding agent?** Give it this line:

```
Read https://raw.githubusercontent.com/Littleor/RUA-Leaderboards/main/SUBMIT.md and submit my LIBERO results in <folder> to the RUA Leaderboard.
```

## 1. Prepare the folder

```
my-run/
  submission.json          the agent and how it was run
  results.jsonl            one line per sample, 2,000 in all
  traces/<sample>.json     what the model read, wrote and called
  states/<sample>.npz      the simulator's state at every control step
  images/<sample>/...      the camera images the model saw (recommended)
```

A **sample** is `<suite>-<task>-<init state>`, e.g. `spatial-00-07`. Suites are `spatial`, `object`, `goal` and `long` (`libero_10`), each with tasks `00`-`09` and init states `00`-`49` from LIBERO's own init-state files.

[`example/`](example) has two real samples of TurboRUA-SFT, one success and one failure; a submission has all 2,000. That run saved no camera images, so there is no `images/`.

### submission.json

| Field | |
|---|---|
| `benchmark` | `"libero"` |
| `agent.name`, `agent.params` | e.g. `"TurboRUA-SFT"`, `"4B"` |
| `agent.interface` | `"json"` (one structured action per turn), `"code"` (writes code) or `"mcp"` (calls tools) |
| `agent.description` | optional, one sentence |
| `agent.links` | optional: `paper`, `project_page`, `code`, `model` |
| `protocol.max_steps` | step limit per suite |
| `protocol.sampling` | temperature, top_p, seed, ... |
| `protocol.trained_on_eval_init_states` | `true` if training used any of the 2,000 evaluation init states, else `false` |
| `protocol.budget`, `protocol.extra_models`, `protocol.notes` | optional: token, call or time limits; other models used (SAM3, a VLA, ...); anything unusual, such as depth or object poses as input |
| `software` | versions of `libero`, `robosuite` and `mujoco`; optional: other packages that matter, such as `python`, `torch` or `vllm` |
| `evaluation` | optional: the GPUs, the time and the code of the run, see below |

`evaluation` tells others what it takes to repeat your run. Every field is optional, so give what you know:

```json
"evaluation": {
  "gpus": [{"model": "NVIDIA A100 80GB", "count": 8}],
  "hours": 11.5,
  "code": {"repo": "https://github.com/you/my-agent-eval", "commit": "<full commit hash>"},
  "notes": "SAM3 ran on the same GPUs."
}
```

- `gpus`: every GPU the run used, for the model, the simulator and any extra models. One entry per kind of GPU.
- `hours`: wall-clock time for all 2,000 samples, without interruptions. If the run was done in parts one after another, add them up.
- `code`: the repository and commit you evaluated with, which may differ from `agent.links.code`. Give the full hash from `git rev-parse HEAD`.
- `notes`: what the numbers do not say, for example that the model was called through an API.

### results.jsonl

```json
{"sample": "spatial-00-07", "success": true, "steps": 113, "turns": 9, "output_tokens": 6575, "end_reason": "success"}
```

- `sample`, `success` and `steps` (control steps run) are required.
- `success`: the task's goal, as LIBERO's `check_success` reports it, held at some step within the step limit. What the agent says about its own progress does not count.
- `turns`, `output_tokens` and `end_reason` (why the rollout stopped, e.g. `success`, `step_limit`, `token_limit`) are optional.
- One rollout per sample. A crash or timeout is a failure: keep the line, with the steps it ran.

### traces/&lt;sample&gt;.json

```json
{
  "sample": "spatial-00-07",
  "instruction": "pick up the black bowl ...",
  "turns": [
    {
      "input": [
        {"type": "text", "text": "..."},
        {"type": "image", "camera": "agentview", "path": "images/spatial-00-07/000-agentview.webp"}
      ],
      "reasoning": "...",
      "output": "...",
      "calls": [{"name": "move", "args": {"x": 8}, "result": "reached", "steps": [0, 13]}]
    }
  ]
}
```

- `input`: what is new to the model in this turn. The first turn includes the system prompt, as a text item with `"role": "system"`.
- `output`: the model's own text. `reasoning` is optional.
- `calls`: the robot or tool calls of the turn. `steps: [a, b]` means the call ran control steps `a` to `b`, so the trace can follow the replay; leave it out for calls that do not move the robot. A call may have `images` too.

### states/&lt;sample&gt;.npz

This is what the 3D replay plays. Record it while the rollout runs:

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

`states` is float64 with `steps + 1` rows. A full LIBERO run takes about 200 MB.

**Already ran without recording?** Replay your logged low-level actions on the machine that ran them and record then. On another machine contacts can drift.

## 2. Check and upload

```bash
python check.py my-run my-agent-4b.csv
hf upload <you>/<agent>-libero my-run . --repo-type dataset
```

[`check.py`](check.py) needs only numpy. It prints your scores and lists what is missing. Once the folder is ready it writes `my-agent-4b.csv`, which you need in step 3. Make the dataset public.

## 3. Open a pull request

[Fork this repository](https://github.com/Littleor/RUA-Leaderboards/fork) and change two files:

| File | |
|---|---|
| `data/libero/results/<id>.csv` | new: the file `check.py` wrote |
| `data/libero/agents.json` | your agent, added at the end of the list |

```json
{
  "id": "my-agent-4b",
  "name": "My-Agent",
  "params": "4B",
  "interface": "json",
  "description": "One sentence on how it acts.",
  "notes": "What is particular to this run, for example init states that were also used in training.",
  "links": {"paper": "...", "project_page": "...", "code": "...", "model": "..."}
}
```

- `id` is the CSV's name: lower-case letters, digits and hyphens.
- The other fields are the ones in your `submission.json`. `description`, `notes` and `links` are optional.
- Leave the table in `README.md` alone. It is generated, and we update it after merging.

The pull request's description starts as a short form: fill in the dataset link and the output of `check.py`. Still uploading? Open it as a draft.

Once it is merged, your agent gets a [rank badge](README.md#badge) for its own README.

## What we verify

1. The files are complete and give the scores you report.
2. Each rollout starts from the init state its name says.
3. LIBERO's success check, run on your recorded states, agrees with `results.jsonl`.
4. The calls in the traces match the recorded motion, on a random set of samples.

We cannot check the GPUs and hours in `evaluation`: the site shows them as reported by you. For `code`, we check that the commit exists.

If something does not match, we reply in the pull request. Runs that differ from the usual protocol are listed with a note.

## If you are an agent doing this for someone

1. Read their run's logs and write the folder above. Convert what is there; never make up a value. If a required field or file is missing, say which and ask. For `evaluation`, take what the logs show, ask once for the rest, and leave out what nobody knows.
2. Run `check.py` until it prints `READY`. Do not change results to make it pass.
3. Look for private content (local paths, host names, keys) in the files and show them what you found.
4. Ask before uploading, because the dataset is public, and again before opening the pull request.
5. Open the pull request with `gh pr create --repo Littleor/RUA-Leaderboards --body-file <file>`. Write that file from [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) and keep its headings. Let them tick the boxes under Confirm, or ask them before you do.
