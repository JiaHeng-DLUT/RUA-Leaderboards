# Submit results

Three steps: put your run in one folder, upload it to Hugging Face, open a pull request with the scores. We verify it and add it to the board.

The full rollouts stay in your dataset, and the leaderboard site shows them. This repository only records which samples passed.

This page is the same for every benchmark. Each benchmark's guide adds its samples, its own fields and how to record its 3D replays:

| Benchmark | Samples | Guide |
|---|---:|---|
| LIBERO | 2,000 | [`submission/libero/SUBMIT.md`](submission/libero/SUBMIT.md) |
| RoboDojo | 2,100 | [`submission/robodojo/SUBMIT.md`](submission/robodojo/SUBMIT.md) |

**Not run yet?** Read the guide first: the replays are best recorded while the agent runs, and for RoboDojo they have to be.

**Using a coding agent?** Give it this line, with your benchmark and folder:

```
Read https://raw.githubusercontent.com/Littleor/RUA-Leaderboards/main/SUBMIT.md and submit my <benchmark> results in <folder> to the RUA Leaderboard.
```

## 1. Prepare the folder

```
my-run/
  submission.json          the agent and how it was run
  results.jsonl            one line per sample
  traces/<sample>.json     what the model read, wrote and called
  states/<sample>.npz      the simulator's state at every control step
  images/<sample>/...      the camera images the model saw (recommended)
```

RoboDojo also needs `scenes/`. If you submit to several benchmarks, each gets its own folder, dataset and entry on the board. Two real samples of each show the format: [`example/libero/`](example/libero) and [`example/robodojo/`](example/robodojo).

### submission.json

These fields are the same for every benchmark. The guides list the others and show a whole file: [LIBERO](submission/libero/SUBMIT.md#submissionjson), [RoboDojo](submission/robodojo/SUBMIT.md#submissionjson).

| Field | |
|---|---|
| `benchmark` | `"libero"` or `"robodojo"` |
| `agent.name`, `agent.params` | e.g. `"TurboRUA-SFT"`, `"4B"` |
| `agent.interface` | `"json"` (one structured action per turn), `"code"` (writes code) or `"mcp"` (calls tools) |
| `agent.training` | optional: `{"sft": true, "rl": false}` for supervised fine-tuning only. Report robot-specific training of the evaluated agent, excluding base model training and frozen tools. Omit any flag you cannot verify. |
| `agent.description` | optional, one sentence |
| `agent.links` | optional: `paper`, `project_page`, `code`, `model` |
| `protocol.sampling` | temperature, top_p, seed, ... |
| `protocol.trained_on_eval_init_states` | `true` if training used any initial state or layout that is evaluated, else `false` |
| `protocol.budget`, `protocol.extra_models`, `protocol.notes` | optional: token, call or time limits; other models used (SAM3, a VLA, ...); anything unusual, such as depth or object poses as input |
| `software` | the versions the guide asks for; optional: other packages that matter, such as `python`, `torch` or `vllm` |
| `evaluation` | optional: the GPUs, the time, the latency per action and the code of the run, see below |

`evaluation` tells others what it takes to repeat your run. Every field is optional, so give what you know:

```json
"evaluation": {
  "gpus": [{"model": "NVIDIA A100 80GB", "count": 8}],
  "hours": 11.5,
  "latency": {"seconds_per_action": 1.8, "hardware": "1 x NVIDIA A100 80GB, 8 rollouts at a time"},
  "code": {"repo": "https://github.com/you/my-agent-eval", "commit": "<full commit hash>"},
  "notes": "SAM3 ran on the same GPUs."
}
```

- `gpus`: every GPU the run used, for the model, the simulator and any extra models. One entry per kind of GPU.
- `hours`: wall-clock time for all samples, without interruptions. If the run was done in parts one after another, add them up.
- `latency`: how long the agent takes to give one action, so that others can tell whether it is fast enough for them.
  - `seconds_per_action`: the average time from sending the model its input to having the action, over all actions of the run. An action is one call that moves the robot. Count reasoning, extra models and failed calls; leave out the time the simulator takes. If one reply holds several actions, divide its time among them.
  - `hardware`: what one copy of the model ran on, and how many rollouts shared it. For a model behind an API, say so.
- `code`: the repository and commit you evaluated with, which may differ from `agent.links.code`. Give the full hash from `git rev-parse HEAD`.
- `notes`: what the numbers do not say, for example that the model was called through an API.

### results.jsonl

One line per sample, for every sample of the benchmark:

```json
{"sample": "spatial-00-07", "success": true, "steps": 113, "turns": 9, "output_tokens": 6575, "end_reason": "success"}
```

- `sample`, `success` and `steps` (control steps run) are required. RoboDojo also needs `score`.
- `success` is the benchmark's own check in the simulator. What the agent says about its own progress does not count.
- `turns`, `output_tokens` and `end_reason` (why the rollout stopped, e.g. `success`, `step_limit`, `token_limit`) are optional.
- One rollout per sample: none is dropped or run again for a better result. The guides say what to do after a crash.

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

This is what the 3D replay plays. What to record depends on the simulator, and each guide has the code: [LIBERO](submission/libero/SUBMIT.md#states), [RoboDojo](submission/robodojo/SUBMIT.md#states-and-scenes).

## 2. Check and upload

```bash
python check.py my-run my-agent-4b.csv
hf upload <you>/<agent>-<benchmark> my-run . --repo-type dataset
```

[`check.py`](check.py) needs only numpy. It prints your scores and lists what is missing. Once the folder is ready it writes `my-agent-4b.csv`, which you need in step 3. Make the dataset public.

## 3. Open a pull request

[Fork this repository](https://github.com/Littleor/RUA-Leaderboards/fork) and change two files, in `data/libero/` or `data/robodojo/`:

| File | |
|---|---|
| `data/<benchmark>/results/<id>.csv` | new: the file `check.py` wrote |
| `data/<benchmark>/agents.json` | your agent, added at the end of the list |

```json
{
  "id": "my-agent-4b",
  "name": "My-Agent",
  "params": "4B",
  "interface": "json",
  "training": {"sft": true, "rl": false},
  "description": "One sentence on how it acts.",
  "notes": "What is particular to this run, for example init states that were also used in training.",
  "links": {"paper": "...", "project_page": "...", "code": "...", "model": "..."}
}
```

- `id` is the CSV's name: lower-case letters, digits and hyphens.
- The other fields are the ones in your `submission.json`. `training`, `description`, `notes` and `links` are optional.
- Leave the tables in `README.md` alone. We update them after merging.

The pull request's description starts as a short form: fill in the dataset link and the output of `check.py`. Still uploading? Open it as a draft.

Once it is merged, your agent gets a [rank badge](README.md#badge) for its own README.

## What we verify

1. The files are complete and give the scores you report.
2. Each rollout starts from the initial state or layout its name says.
3. The recorded states agree with `results.jsonl`. The guides say how we compare them.
4. The calls in the traces match the recorded motion, on a random set of samples.

We cannot check the GPUs, hours and latency in `evaluation`: the site shows them as reported by you. For `code`, we check that the commit exists.

If something does not match, we reply in the pull request. Runs that differ from the usual protocol are listed with a note.

## If you are an agent doing this for someone

1. Read the benchmark's guide too: [LIBERO](submission/libero/SUBMIT.md) or [RoboDojo](submission/robodojo/SUBMIT.md). If you were not told which benchmark it is, ask.
2. Read their run's logs and write the folder above. Convert what is there; never make up a value. If a required field or file is missing, say which and ask. For `evaluation`, take what the logs show, ask once for the rest, and leave out what nobody knows.
3. Run `check.py` until it prints `READY`. Do not change results to make it pass.
4. Look for private content (local paths, host names, keys) in the files and show them what you found.
5. Ask before uploading, because the dataset is public, and again before opening the pull request.
6. Open the pull request with `gh pr create --repo Littleor/RUA-Leaderboards --body-file <file>`. Write that file from [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) and keep its headings. Let them tick the boxes under Confirm, or ask them before you do.
