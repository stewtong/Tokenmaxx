# Which routing policies were tested?

Each study compares against a fresh direct Astra response on the same task. The final column identifies the main decision or comparison. [Secondary comparisons](../results/README.md) reuse some of these answers.

| Study and data key | Tasks | Candidate | Comparison |
|---|---:|---|---|
| Pilot · `pilot` | 6 | DSV alone or DSV followed by Astra review | Synthetic issue logs, two repeats. Tests the harness only. |
| Field · `field` | 30 | The same two routes on paper triage, load analysis and worker checks | Ten tasks per category, two repeats. Select an eligible route per category on these data. |
| Holdout · `holdout` | 30 | DSV on load analysis, Astra elsewhere | Two repeats on new tasks. Test the 29% Field estimate. |
| Daily · `daily` | 100 | DSV on endpoint analysis, Astra elsewhere | Two runs per model. The primary analysis pairs a preassigned Astra run with the opposite round for the policy. |
| Verified · `verified` | 100 | DSV, then an exact local check and conditional Astra | Test savings above 18%. A separate local solver replay uses no models. |
| Judgment · `language` | 100 | DSV on every task, then format and quote checks with conditional Astra | First open-ended study. Test savings above 18%. |
| Selective · `selective` | 100 | DSV with the same checks only for operating decisions and latency diagnosis | Astra elsewhere. Test savings above 15.1%. |
| Guarded · `guarded` | 100 | Selective plus [wording and evidence checks](../../tokenmaxx/guarded.py) | Patterns developed on the preceding study. Test on fresh tasks above 15.1%. |
| Self-review · `semantic` | 100 | DSV on all tasks, local checks, then a separate DSV review | One Astra fallback on failure. Test savings above 15.1%. |
| Sol · `cross` | 100 | DSV on all tasks, local checks, then GPT-6.2 Sol review | Same review instructions and fallback rule on new tasks. Test savings above 15.1%. |

## What the models saw

The early tasks asked for exact fields from bounded inputs. The five open-ended studies asked for a technical update, an operating decision, a regression test, research prioritization or a latency diagnosis. Counts by workflow appear under `workflows` in the [data](../results/studies.json).

The local format check required a JSON object with an answer of 1 to 60 words and a supporting quotation of 8 to 100 characters. Whitespace was normalized before matching. A failed check sent the original prompt to Astra. The semantic reviewer received the task, source and draft. It could accept or reject, never edit. Invalid verdicts also triggered fallback. See the [review instructions](../../tokenmaxx/semantic.py) and [Sol configuration](../../tokenmaxx/cross.py). The public template uses a generic host label.

## How to read the secondary rows

- Field selected the least expensive eligible option per workflow on the evaluation sample. Holdout tested that selection independently.
- A shared control reuses the original Astra result on unchanged tasks. Daily also reports two full rounds of DSV alone versus Astra alone.
- Latency-only replays change the route only for latency diagnosis. Operations + latency replays change those two categories. All other answers stay fixed. A replay is an estimate using existing results.
- The unfinished synthetic setup has no sealed outcome and contributes no observations.
