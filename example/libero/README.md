# Example: TurboRUA-SFT

Two real LIBERO rollouts of [TurboRUA-SFT](https://huggingface.co/336labs/Qwen3.5-4B-TurboRUA-SFT), in the format that [SUBMIT.md](../../SUBMIT.md) and the [LIBERO guide](../../submission/libero/SUBMIT.md) ask for. A submission has all 2,000.

| Sample | Task | Result |
|---|---|---|
| `spatial-00-07` | pick up the black bowl between the plate and the ramekin and place it on the plate | success after 113 steps, 9 turns |
| `goal-05-31` | push the plate to the front of the stove | failure: all 300 steps used, 15 turns |

| File | |
|---|---|
| [`submission.json`](submission.json) | the agent and how it was run |
| [`results.jsonl`](results.jsonl) | one line per sample |
| [`traces/`](traces) | what the model read, wrote and called, turn by turn |
| [`states/`](states) | the simulator's state at every control step |

Two things to know about this run:

- **There are no camera images.** The evaluation did not save them. The traces still mark where the model saw one (`agentview`, `wrist`), but without a `path`. If you have the images, include them.
- **The states were recorded afterwards.** The evaluation saved every action but not the simulator's state. We ran the same actions again on the same machine and recorded the state at each step. Both replays match the original log: the arm's state after every call, and the outcome. If you record the states while your agent runs, you can skip this.
