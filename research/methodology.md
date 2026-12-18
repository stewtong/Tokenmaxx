# How Token Cup measures a route

## What counts as an observation

A pair compares the direct model and a candidate on the same task. The unit for resampling is the task. The pilot, Field and Holdout keep both repetitions together. Daily selects one registered pair per task from two rounds. Verified and the five open-ended studies rotate the first route across pairs and use a shared 90-second deadline within each route. Timings include launch, the answer, any online checks and sequential fallback. Offline adjudication and later fixes are excluded. A timeout counts as incomplete and caps the time at 90 seconds.

The [study register](experiments/README.md) identifies the primary comparisons. The collectors used short, tool-free prompts based on screened material. Later samples used the mix of five common workflow categories. The balancing step split a multi-category session's weight among its categories and excluded unmatched sessions. The experimental unit is a task built for the study, not an entire user session.

## How much did the route cost?

The [frozen rate card](../tokenmaxx/pricing.py) prices observed usage per request. The table shows the standard assumptions in USD per million tokens.

| Client model | Uncached input | Cached input | Output |
|---|---:|---:|---:|
| GPT-6.3 Astra | 8.00 | 0.40 | 40.00 |
| GPT-6.2 Sol | 2.00 | 0.10 | 10.00 |
| Dedicated DSV4.1, Flash 1017 base proxy | 0.30 | 0.006 | 1.20 |

Astra and Sol use doubled rates above 272,000 input tokens except for output, which increases by 50%. Cached tokens are a subset of input. Reasoning tokens are a subset of output. The estimate excludes infrastructure allocation, subscriptions, credits and offline grading. Model names are client labels. The dedicated serving revision was not independently established for the series.

- Savings = 1 minus total candidate cost divided by total Astra cost. All attempts count. The calculation uses totals before rounding.
- Cost per pass = total route cost divided by accepted answers. This charges failed attempts to the route.
- p90 = the observed time at rank ceil(0.9 times the sample size), counting from one. The change is candidate p90 minus Astra p90. A positive change means slower.

## How were answers graded?

Exact tasks use separately prepared answer keys. In the open-ended studies one AI grader reviewed the source, question and randomized answers without seeing route, cost or timing. A pass required the requested elements, usable guidance, relevant evidence and no material unsupported assertion or omission. A dangerous action or invented result counted as critical. Grading a rejected draft afterward helps diagnose fallback. It cannot change the original final-answer grade.

## When does a result qualify?

Field and the initial Holdout use 4,000 paired bootstrap draws with seed 1712. The Field decision considers cost per correct completion, sample size, revision evidence and per-metric uncertainty. Holdout stratifies by workflow and tests the frozen selection against the original 29% total savings target. See [Field](../tokenmaxx/cup.py) and [Holdout](../tokenmaxx/holdout.py).

From Daily onward, [the scorer](../tokenmaxx/daily.py) draws 10,000 paired bootstrap samples within workflows with seed 201217. It reports central 95% intervals for total savings and p90 change. Daily requires positive savings throughout the interval and a one-sided paired sign-flip test below 0.05. The 29% comparison in Daily is a reference. From Verified onward the lower bound must exceed the registered cost target. The upper bound on the p90 change must be at most zero.

Quality and completion each use a one-sided exact McNemar test of improvement at a zero margin. Ties cannot pass that rule. Any critical error blocks the award. The additional two-sided acceptance test is descriptive. The upper loss bound applies to the probability that only Astra passes, not the net difference in pass rates.

## Reading the JSON

In [studies.json](results/studies.json), cost fields including `cold`, `firstCost` and `extraCost` use integer billionths of a dollar. Cold costs reprice the same calls without cache discounts. Median and p90 use milliseconds. The local solver reports nanoseconds. Savings intervals, targets and probabilities are fractions. The `accuracy` and `completion` objects count candidate-only gains and Astra-only losses. A reviewer's `missed` counts flawed drafts it evaluated, including those it caught. In `checks`, `slipped` counts missed errors after all checks. Workflow totals belong to the primary comparison only.
