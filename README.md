<div align="center">

<p><a href="https://littleor.github.io/RUA-Leaderboards/"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
  <img src="assets/logo.svg" alt="RUA Leaderboard" width="340">
</picture></a></p>

### Robot-use Agents (RUA), judged sample by sample

<a href="https://littleor.github.io/RUA-Leaderboards/"><img src="assets/badges/leaderboard.svg" alt="Leaderboard website"></a>
<a href="SUBMIT.md"><img src="assets/badges/submit.svg" alt="Submit your RUA"></a>
<a href="https://arxiv.org/abs/2612.21840"><img src="assets/badges/paper.svg" alt="TurboRUA paper (arXiv)"></a>

</div>

**RUA Leaderboard** compares robot-use agents (RUAs): vision-language models that operate a robot through actions, code or tool calls. This repository records **which samples each agent passed** on each benchmark.

<p align="center"><a href="https://littleor.github.io/RUA-Leaderboards/"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/rollouts-dark.svg">
  <img src="assets/rollouts.svg" width="100%" alt="One panel per agent with one square per LIBERO rollout, green if it passed">
</picture></a></p>
<p align="center"><sub>One square per LIBERO rollout, green if it passed. Each row is a task, each column an initial state; top to bottom: Spatial, Object, Goal, Long.</sub></p>

- **Compare sample by sample.** Agents with similar averages fail on different samples.
- **Score any subset.** [Average the samples a paper used](#score-a-subset), without re-running anything.
- **Open a rollout.** The [website](https://littleor.github.io/RUA-Leaderboards/) shows what the agent read and wrote, next to a 3D replay.

## News

- **2026-12-23:** We released the [leaderboard website](https://littleor.github.io/RUA-Leaderboards/) and the initial results on [LIBERO](#libero).

## Benchmarks

- [x] [LIBERO](#libero)
- [ ] RoboDojo (coming next)

## Results

### LIBERO

Success rate (%) over 2,000 samples: 4 suites × 10 tasks × 50 initial states.

<!-- scores:start (generated, do not edit by hand) -->

| Agent | Params | Interface | Spatial | Object | Goal | Long | Average | Per sample |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [SPAR-9B-RL-LIBERO-Fast](https://arxiv.org/abs/2612.22941) | 9B | JSON actions | 98.8 | 100.0 | 99.0 | 97.8 | **98.9** | [csv](data/libero/results/spar-9b-rl-libero-fast.csv) |
| [PyRUA-Coder-1.0](https://arxiv.org/abs/2612.17172) | 27B | Code | 89.0 | 99.8 | 82.8 | 87.6 | **89.8** | [csv](data/libero/results/pyrua-coder-1-0.csv) |
| [TurboRUA-RL](https://arxiv.org/abs/2612.21840) | 4B | JSON actions | 86.0 | 95.4 | 66.0 | 51.2 | **74.7** | [csv](data/libero/results/turborua-4b-rl.csv) |
| [PEAR-27B](https://arxiv.org/abs/2611.18562) [^paper] | 27B | JSON actions | 85.8 | 97.0 | 61.4 | 53.2 | **74.4** | – |
| [TinyAstral-4B](https://arxiv.org/abs/2610.41216) | 4B | JSON actions | 81.2 | 95.2 | 74.2 | 46.4 | **74.3** | [csv](data/libero/results/tinyastral-4b.csv) |
| [CaPtain-4B](https://arxiv.org/abs/2610.40799) | 4B | Code | 95.8 | 95.0 | 64.4 | 39.2 | **73.6** | [csv](data/libero/results/captain-4b.csv) |
| [TurboRUA-SFT](https://arxiv.org/abs/2612.21840) | 4B | JSON actions | 87.6 | 95.2 | 63.2 | 43.0 | **72.3** | [csv](data/libero/results/turborua-4b-sft.csv) |
| [Fast-RUA-4B-SFT](https://arxiv.org/abs/2612.06021) | 4B | Code | 69.0 | 87.4 | 74.0 | 46.0 | **69.1** | [csv](data/libero/results/fast-rua-4b-sft.csv) |
| [PyRUA-Lean-Coder-4B](https://arxiv.org/abs/2610.01939) | 4B | Code | 78.0 | 68.4 | 69.6 | 36.4 | **63.1** | [csv](data/libero/results/pyrua-lean-coder-4b.csv) |
| [Neso-4B](https://arxiv.org/abs/2612.02557) | 4B | MCP tools | 64.6 | 7.4 | 23.6 | 0.4 | **24.0** | [csv](data/libero/results/neso-4b.csv) |
| [Guava-4B](https://arxiv.org/abs/2606.18363) | 4B | JSON actions | 32.0 | 10.6 | 29.2 | 7.4 | **19.8** | [csv](data/libero/results/guava-4b.csv) |

<!-- scores:end -->

[^paper]: Numbers from the paper. We did not run this agent, so it has no per-sample results.

- **Success** is LIBERO's own goal check, as the simulator reports it. What the agent says about its progress does not count.
- **Each agent runs in its own harness.** Budgets (steps, calls, time), extra models (such as SAM3 or a VLA) and the moment the goal is checked differ, so a score describes the agent together with its harness.
- **Read `notes` in [`agents.json`](data/libero/agents.json) before comparing.** It lists what is particular to a run, for example initial states that were also used in training.

## Data

```text
data/<benchmark>/
  results/<agent>.csv   one row per sample: 1 passed, 0 failed
  agents.json           name, size, interface, links and notes of each agent
  tasks.csv             the tasks and their instructions
```

```csv
sample,success
spatial-00-00,1
spatial-00-01,1
```

Prompts, model outputs and 3D replays are on the [website](https://littleor.github.io/RUA-Leaderboards/), where you can open the rollouts one by one. Here, only the two samples in [`example/`](example) have them.

A sample is `<suite>-<task>-<initial state>`. `spatial-00-07` is LIBERO-Spatial, task 0, initial state 7, in LIBERO's default task order and with its own init-state files.

| Suite | In LIBERO |
|---|---|
| `spatial` | `libero_spatial` |
| `object` | `libero_object` |
| `goal` | `libero_goal` |
| `long` | `libero_10` |

### Score a subset

Pick the samples a paper used and average them. This scores initial states 11–16 of every task:

```python
import csv

def load(agent):
    with open(f"data/libero/results/{agent}.csv") as f:
        return {row["sample"]: int(row["success"]) for row in csv.DictReader(f)}

results = load("captain-4b")
subset = [s for s in results if 11 <= int(s.split("-")[2]) <= 16]
print(f"{100 * sum(results[s] for s in subset) / len(subset):.1f}% of {len(subset)}")
```

## Submit

Put your run in one folder, upload it to Hugging Face and [open a pull request](SUBMIT.md#3-open-a-pull-request) with the scores. We verify it, then add it here and to the site.

| | |
|---|---|
| [`SUBMIT.md`](SUBMIT.md) | what to send, and how; a coding agent can follow it too |
| [`check.py`](check.py) | checks a submission folder, prints its scores and writes the CSV for the pull request |
| [`example/`](example) | two real samples of TurboRUA-SFT in the submission format |

Found a wrong result? [Open an issue](https://github.com/Littleor/RUA-Leaderboards/issues) with the agent and the sample id.

## Badge

Every agent with results here has a badge with its rank. Put it in your README with one line, using your agent's `id` from [`agents.json`](data/libero/agents.json):

[![TurboRUA-RL on the RUA Leaderboard](https://raw.githubusercontent.com/Littleor/RUA-Leaderboards/badges/libero/turborua-4b-rl.svg)](https://littleor.github.io/RUA-Leaderboards/model/turborua-4b-rl/)

```markdown
[![TurboRUA-RL on the RUA Leaderboard](https://raw.githubusercontent.com/Littleor/RUA-Leaderboards/badges/libero/turborua-4b-rl.svg)](https://littleor.github.io/RUA-Leaderboards/model/turborua-4b-rl/)
```

- [**All badges**](https://github.com/Littleor/RUA-Leaderboards/tree/badges#readme), each with its line to copy.
- The rank updates by itself when the leaderboard changes.
- It follows the reader's light or dark theme.

## Citation

If you use the RUA Leaderboard, please cite [TurboRUA](https://arxiv.org/abs/2612.21840), the work it was released with.

```bibtex
@misc{zhang2026thinkfasteractbetter,
  title         = {Think Faster, Act Better: Scaling Down Tool-Free Robot-Use Agents},
  author        = {Dengming Zhang and Jun-Tao Tang and Kengyi Wang and Xiru Hu and Chenyu Wang and Minghao Liu and Enrong Xie and Yilin Yang and Mingda Chen},
  year          = {2026},
  eprint        = {2612.21840},
  archivePrefix = {arXiv},
  primaryClass  = {cs.RO},
  url           = {https://arxiv.org/abs/2612.21840}
}
```
