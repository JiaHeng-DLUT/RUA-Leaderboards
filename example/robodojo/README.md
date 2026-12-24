# Example: SPAR-9B-RL-RoboDojo

Two real RoboDojo rollouts of [SPAR-9B-RL-RoboDojo](https://huggingface.co/manyuan97/SPAR-9B-RL-RoboDojo), which we ran and recorded, in the format that [SUBMIT.md](../../SUBMIT.md) and the [RoboDojo guide](../../submission/robodojo/SUBMIT.md) ask for. A submission has all 2,100.

| Sample | Task | Result |
|---|---|---|
| `stack_bowls-02` | Stack the three bowls together. | success after 115 steps, 29 turns |
| `cover_blocks-00` | Cover the blocks from left to right, remember their colors, then uncover them in the order: red, green, and blue. | failure after 168 steps, 44 turns, with a process score of 0.05 |

| File | |
|---|---|
| [`submission.json`](submission.json) | the agent and how it was run |
| [`results.jsonl`](results.jsonl) | one line per sample |
| [`traces/`](traces) | what the model read, wrote and called, turn by turn |
| [`states/`](states) | everything that moves, at every control step |
| [`scenes/`](scenes) | the scene as each episode began |

**The camera images are left out** to keep this repository small. The traces still mark where the model saw one (`head`, `left_wrist`, `right_wrist`), but without a `path`. Include yours.
