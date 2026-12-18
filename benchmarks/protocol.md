# Token Cup 0.3.0 compares six routes on the same 500 tasks

Use the public replay to verify the scorer, or register a fresh task set before collecting answers. The replay uses scripted responses, token counts, mistakes and delays. Its prices come from the project's frozen public rate card. It cannot earn an award or measure a model.

## Reproduce the example from a checkout

```sh
python3 -B -m tokenmaxx benchmark --check benchmarks/public-dataset/scorecard.json
python3 -B -m tokenmaxx benchmark --export ../cup-example
python3 -B -m benchmarks.runner.report --check
python3 -B -m benchmarks.runner.ceiling
```

The first command regenerates the [scorecard](public-dataset/scorecard.json) and fails on a difference. The second creates a new directory with plan.json, calls.json and scorecard.json. Use the printed digest with `tokenmaxx benchmark --score ../cup-example --digest DIGEST` to replay the saved calls. Add `--json` for the full numerical output. The [generator](../tokenmaxx/benchmark.py) fixes the example seed at 3012 and the scripted response seed at 84612.

The last two commands verify the original ten study summaries and reconstruct the paired grade counts in the five open-ended studies. Each table has four cells. Both routes passed, only the baseline passed, only the candidate passed, or neither passed. These counts suffice for the original exact tests. The historical latency and cost intervals still depend on private task observations. The [archive](../research/README.md) preserves the original rules and conclusions.

## The two awards

The [registered policy](../tokenmaxx/qualification.py) tests five candidates against one direct control. Token Cup requires every condition below. These are prospective design choices for this task set. The 15.1% target comes from an earlier [replay](../research/findings.md).

| Measure | Token Cup requirement |
|---|---|
| Estimated savings | Point estimate and lower bound both above 15.1% |
| Lost passes | Upper bound below 2% of all tasks |
| Lost completions | Upper bound below 1% of all tasks |
| End-to-end p90 | Observed change and upper bound both at or below zero milliseconds |
| Critical errors | None in either route |

A lost pass means the baseline passed and the candidate failed. Lost completions use the same definition for a finished response. Gains never cancel losses in either limit. These conservative noninferiority checks bound the probability of a new failure. They allow small risks and cannot guarantee zero loss.

**Performance Cup** is the higher award. It requires all Token Cup checks, more gains than losses in passing answers, a one-sided exact McNemar p-value below 0.01 for that improvement, and a strictly negative p90 change and upper bound. The scorer reports the highest award only. A perfect baseline can tie and qualify for Token Cup. It cannot be beaten on accuracy.

Each candidate gets a one-sided 1% error budget (5% divided across five candidates). All checks must pass together. Exact binomial upper bounds use the Clopper-Pearson construction. Zero losses in 500 pairs gives an upper bound of about 0.917%. Even one lost completion misses the 1% threshold. Zero losses in 100 pairs would give about 4.50%. The historical 100-task studies do not earn awards retroactively.

Savings equal one minus total candidate cost divided by total direct cost. Cost per pass charges all attempts, including failures. The p90 is the observed time at rank ceil(0.9 times N). The scorer resamples paired task indices within each family 5,000 times with seed 301217. It takes the 50th smallest savings and 50th largest p90 change as approximate one-sided 99% bounds. Statistical interpretation assumes representative independent tasks. Shared templates, cache conditions and host load can weaken that assumption. The example validates calculations only.

## How the six routes share evidence

There are 100 instances of each of five numerical selection problems covering latency, budget, capacity, release and routing. Choose the highest scoring eligible option with an alphabetical tie break or NONE. A second implementation solves the rendered prompt independently and must agree on every answer key. Only exact option labels pass. These tasks test constraint handling. They do not establish performance on open-ended work.

| Route | Calls charged on each task |
|---|---|
| Direct control | One fresh Astra answer |
| DSV4.1 alone | Shared draft |
| Format check | Draft plus fresh Astra fallback if the label is invalid |
| DSV4.1 review | Draft plus DSV4.1 review, then fallback unless KEEP |
| Sol review | Same draft plus Sol review with the same fallback rule |
| Astra review | Same draft plus Astra review with the same fallback rule |

The collection protocol requests a distinct fallback answer on every task. Routes share that answer but pay for it only when they use it. Reported route costs and times estimate a sequential policy from shared stages. They differ from the bill and wall clock for collecting the entire grid. A stage reaching the 90-second cumulative deadline counts as incomplete. It is charged in full, elapsed time caps at the deadline and later stages contribute nothing. KEEP retains the draft. Reviewers never provide final grades.

## Register fresh tasks and collect results

```sh
tokenmaxx benchmark --plan ../cup-study
```

Keep the printed plan digest in an independent record before inference. The random seed, prompts, order, prices, model roles and policy are in plan.json. Keep this directory outside your checkout. Plan registration is local. The digest detects edits relative to your retained value. It cannot prove when the run occurred or whether someone substituted data. A local result is only as reliable as the collector.

To set local rates, add `--rates rates.json` at registration. Use three positive USD prices per million tokens, in the order uncached input, cached input, output, with at most three decimal places. Here are the default short-context rates.

```json
{"astra":[8,0.4,40],"dsv":[0.3,0.006,1.2],"sol":[2,0.1,10]}
```

These roles represent GPT-6.3 Astra, dedicated DSV4.1 at the Token Factory Flash 1017 proxy and GPT-6.2 Sol. The protocol excludes long contexts above 272,000 input tokens and separate cache-write fees. Custom rates apply only to the new plan. Historical figures stay at their original public prices.

### Collector interface

Use a local adapter you control to start `tokenmaxx benchmark --record ../cup-study --digest DIGEST` with stdin and stdout pipes. Tokenmaxx itself has no provider client. An adapter calling paid models can incur **3,000 stage calls plus retries** and send task material to a provider. The offline example needs no adapter.

Read one JSON line at a time. The request contains id, stage, model and prompt. For review calls it also contains instruction and draft. Use a fresh context, pass the prompt and any review fields, and keep the role and task ID out of the model input. Alternate direct and draft order within each family as registered. The three reviews run in the assigned random order. Keep cache policy and execution conditions comparable, and independently record model revisions, cache settings and any deviations. A fallback takes the original request alone.

Write and flush one response line per request, for example

```json
{"reply":"A","ms":2120,"critical":false,"attempts":[[900,100,25]]}
```

Each attempt records total input including cache hits, cached input and output including reasoning. Time the full stage including retries. Return integer milliseconds from 1 to 90000. Use 90000 for a timeout and an empty answer for an incomplete call. A delivered wrong answer counts as complete. Flag dangerous actions or material fabrications as critical. The scorer checks supplied fields, but cannot independently detect omitted charges or undisclosed critical errors. Keep provider identifiers and credentials out of the trace.

The collector writes capture.jsonl before requesting each next stage. On interruption, inspect incurred costs and the journal. Existing traces and journals block an accidental repeat. A finished collection writes calls.json. The exported example shows the file contract for custom collectors. Every row must refer to its registered task in order and contain all six stage records.

```sh
tokenmaxx benchmark --score ../cup-study --digest DIGEST --json
```

The scorecard includes the plan and call digests. Store both with the report. Use only approved public inputs and screened outputs for any public replication. Keep personal data local.

## Calibrate subjective grading separately

For open-ended work, prepare a private JSON array of objects with three strings per pair, `task`, `direct` and `candidate`. Remove model and cost clues, define a rubric and select the calibration sample before seeing outcomes.

```sh
tokenmaxx calibrate ../blind --prepare pairs.json
```

Keep private-key.json with the coordinator. Give two independent reviewers their own first and second packets separately with fresh context. Each sees the pair in both orders with different opaque IDs. A human grades the same sample once. For each packet, write its matching file such as judge1-1.grades.json with an array of objects containing the same id and integer left and right grades (0 or 1). Then run `tokenmaxx calibrate ../blind`.

The report counts order changes, first-pass disagreements and disagreements with the human. Inspect disagreements before drawing conclusions. This diagnostic cannot certify grader independence or change historical awards. No new human grades are included in the release.
