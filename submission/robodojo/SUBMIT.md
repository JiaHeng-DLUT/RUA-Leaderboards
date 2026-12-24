# Submit RoboDojo results

[`SUBMIT.md`](../../SUBMIT.md) has the three steps and the files every benchmark shares. Read it first; this page adds what is particular to [RoboDojo](https://github.com/RoboDojo-Benchmark/RoboDojo).

**We need your runs.** Online 3D replay is already fully supported for RoboDojo. But our compute is limited, so we are evaluating only some of the released checkpoints ourselves. Once your results are here, others can look them up, replay them and cite your paper.

**Before you run,** add the [recorder](#states-and-scenes): `states/` and `scenes/` have to be recorded while the agent runs.

## Samples

A **sample** is `<config>-<layout>`, e.g. `stack_bowls-07` or `hang_mugs_random-12`: one of RoboDojo's 54 configs, and a layout of layout set 0 for `arx_x5`, with two digits. There are 2,100.

- The 12 Generalization tasks have 25 standard samples and 25 `_random` ones, the other 30 tasks have 50 each. [`tasks.csv`](../../data/robodojo/tasks.csv) lists them.
- Run each config's first layouts: `00`-`24` or `00`-`49`.
- **Unstable layouts are replaced**, as RoboDojo's own client does. If its check rejects a layout at the reset, or PhysX breaks during the episode, that layout does not count and the config's next spare one (`25` or `50`, then the one after) takes its place. List what was replaced in `protocol.replaced_layouts`.
- **Everything else counts.** If the simulator crashed, you may run the sample again, at most twice. After three crashes it is a failure.

[`example/robodojo/`](../../example/robodojo) has two real samples of SPAR-9B-RL-RoboDojo, one success and one failure, without their camera images.

## submission.json

Besides the [shared fields](../../SUBMIT.md#submissionjson):

| Field | |
|---|---|
| `protocol.replaced_layouts` | the unstable layouts, e.g. `["fill_egg_holder-00"]`, or `[]` |
| `protocol.trained_on_eval_init_states` | `true` if training used any of the evaluation layouts, else `false` |
| `protocol.max_steps` | not needed: RoboDojo has a step limit for each task. If you changed one, say so in `protocol.notes` |
| `software` | the commits of `robodojo` and `robodojo_assets` (the Hugging Face dataset with its assets), and the version of `isaac_sim`; optional: `isaac_lab`, `curobo` and others |

```json
{
  "benchmark": "robodojo",
  "agent": {"name": "My-Agent", "params": "4B", "interface": "json", "links": {"paper": "...", "code": "...", "model": "..."}},
  "protocol": {
    "sampling": {"temperature": 0.5, "top_p": 0.95},
    "trained_on_eval_init_states": false,
    "replaced_layouts": ["fill_egg_holder-00"],
    "notes": "Simulated on A100 GPUs, which have no RT cores."
  },
  "software": {
    "robodojo": "d419d611ff7c5541be986c43e63420fa70e792c8",
    "robodojo_assets": "7289160159f99f9a65d3dc56921b053e14676326",
    "isaac_sim": "5.1.0"
  },
  "evaluation": {
    "gpus": [{"model": "NVIDIA A100 80GB", "count": 8}],
    "latency": {"seconds_per_action": 1.8, "hardware": "1 x NVIDIA A100 80GB, 8 rollouts at a time"}
  }
}
```

- RoboDojo's scoring rules still change between commits, so give the commit you ran.
- If the GPU that rendered the camera images has no RT cores (A100, H100), say so in `protocol.notes`: the images can differ.

## results.jsonl

```json
{"sample": "stack_bowls-01", "success": true, "score": 1.0, "steps": 128, "turns": 30, "end_reason": "success"}
```

- `sample`, `success`, `score` and `steps` (control steps run) are required.
- `success` and `score` are RoboDojo's own, as its client writes them to `_result.json`: `score` is 1 for a success, else the process score from 0 to 1.
- If a sample was run again after a crash, add `attempt`: which run counts, from 1 to 3.
- A sample whose simulator crashed three times has `"success": false, "score": 0, "steps": 0, "end_reason": "error"`, and needs no other files.

## states and scenes

`states/<sample>.npz` holds everything that moves at every control step, `scenes/<sample>.usdc` the scene as the episode began. [`recorder.py`](recorder.py) writes both. It works with any agent and only reads from the simulator:

```python
from recorder import Recorder

env.reset(seed=[layout_id])                    # RoboDojo's evaluation environment
recorder = Recorder(env, "RoboDojo/Assets")    # before the first action
...
env.take_action(action)
recorder.step(action)                          # after every control step
...
recorder.save(f"states/{sample}.npz", f"scenes/{sample}.usdc")
```

- **Run one environment per simulator** (`num_envs: 1`): the recorder saves the whole stage.
- **States** hold the pose of every rigid body and robot link, the joints, every cloth vertex and liquid particle, the joint commands and the process score. The head of `recorder.py` lists the arrays.
- **Scenes** refer to RoboDojo's assets and hold none themselves. That is why we need the commit in `software.robodojo_assets`.
- A full run takes about 7 GB without images: under 2 MB for most samples, 20 to 50 MB for those with cloth or liquid.

**Already ran without recording?** [Open an issue](https://github.com/Littleor/RUA-Leaderboards/issues) before you run everything again. We have not tested whether replaying logged actions gives the same episodes in Isaac Sim, and nothing may be made up in their place.

## Scores

[`check.py`](../../check.py) prints the success rate and the score of each dimension. The average leaves out Open, as RoboDojo's own does.

## How we verify success

Each recording has to start from its scene, with the layout its name says. We compare `results.jsonl` with the process score and the final state in the recordings.
