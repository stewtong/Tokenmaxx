# Issues 500 found cheaper routes, but none cleared the speed and quality checks

**Keep Astra as the default for this task.** Adaptive saved an estimated $6.49 on $14.22 of inference at public rates. It answered two fewer issues correctly and added 599 ms at the 90th percentile. Forecast avoided 30 fallbacks but gave up $2.05 of those savings and one more correct answer. Its observed 61 ms speed gain was too small to establish parity.

[Compare the routes](https://stewtong.github.io/Tokenmaxx/#cup) · [Numeric summary](summary.json) · [Scoring code](../../tokenmaxx/qualification.py) · [Earlier studies](../README.md)

## Forecast saved 31.17% and missed three more issues than Astra

The final collection measured four calls on each of 500 issues. Two independent Astra answers supplied the reference and the route’s direct or fallback answer. DSV4.1 answered once with thinking off and once with thinking on. We reconstructed each route from those calls. Forecast was the primary test. Adaptive was its control. The correctness variants came later and reused the measurements offline.

| Route | Est. cost | Saved | 99% floor | Correct | Lost / gained | p90 | Change | 99% upper change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Astra alone | $14.217 | | | 487 | | 7.641 s | | |
| Adaptive | $7.731 | 45.62% | 38.92% | 485 | 6 / 4 | 8.240 s | +599 ms | +1,176 ms |
| Forecast | $9.786 | 31.17% | 24.75% | 484 | 5 / 2 | 7.580 s | −61 ms | +397 ms |
| Correctness, offline | $12.962 | 8.83% | 1.37% | 486 | 2 / 1 | 7.580 s | −61 ms | +236 ms |
| Off only, offline | $12.961 | 8.83% | 1.34% | 486 | 2 / 1 | 7.579 s | −62 ms | +211 ms |
| On only, offline | $13.088 | 7.94% | 0.38% | 486 | 2 / 1 | 7.612 s | −29 ms | +353 ms |

Each loss is an issue Astra got right and the route missed. A gain is the reverse. The one-sided 99% upper bounds on losses were 2.89% for Adaptive, 2.60% for Forecast and 1.67% for Correctness. Gains affect the total score but cannot offset a loss in this test.

All comparisons above completed 500 tasks with no critical errors. Under the [v0.3.0 rules](../../benchmarks/protocol.md), savings and their lower bound must exceed 15.1%. The p90 change and its upper bound must both be at most zero. Exact binomial upper bounds must stay below 2% for lost passes and 1% for lost completions. The study used one-sided 99% limits for five candidates and 5,000 paired resamples within software families for cost and time. These limits apply within a comparison round. They do not account for repeated experimentation across rounds. Offline replays cannot win awards.

## Most of the correctness predictor’s apparent savings came from sampling

| Route | DSV4.1 attempts | Fallbacks | Wrong drafts kept | Independent Astra | Direct calls held fixed | Correct with fixed calls | Fixed p90 change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Adaptive | 266 | 47 | 5 | 45.62% | 43.47% | 486 | +649 ms |
| Forecast | 150 | 17 | 3 | 31.17% | 25.69% | 485 | +111 ms |
| Correctness | 19 | 1 | 0 | 8.83% | 2.97% | 487 | −23 ms |
| Off only | 17 | 0 | 0 | 8.83% | 2.98% | 487 | −45 ms |
| On only | 19 | 6 | 0 | 7.94% | 2.53% | 487 | +105 ms |

The independent comparison uses a separate Astra sample even when both routes choose Astra immediately. The sensitivity check reuses the reference on those decisions. Fallback still pays for its own call. With 481 direct decisions held fixed, the combined correctness predictor saved $0.42 instead of $1.26. The 19 remaining issues accounted for just 3.22% of the reference cost. Even free answers on all 19 could never reach 15.1%.

**Adaptive** sends scores below 0.70 directly to Astra, uses thinking on from 0.70 up to but excluding 0.75 and turns thinking off at higher scores. A local text check looks for support in identifiers and edited lines. It sends missing answers, NONE and unsupported choices to Astra.

**Forecast** also sends drafts with a predicted rejection score of at least 0.20 directly to Astra. The score ranks risk. Among 116 extra direct decisions, 30 avoided a rejection, 84 displaced a correct draft and two prevented a wrong one. Skipping 30 rejected drafts saved about $0.06. Replacing the 86 accepted drafts cost about $2.12. Differences use unrounded costs.

**Correctness** separately predicted a correct answer, an accepted error and rejection for each mode. It tried thinking off 12 times and on seven times. The forests used prompt features from two earlier rounds, holding out each evaluated family and its repositories. Within the 400 training issues per fold, inner family splits set thresholds and calibrated rejection estimates. Each rule selected its cheapest eligible mode including expected fallback. Analysts had already seen the test outcomes before designing this replay. Only a fresh sample could validate it.

### What perfect foresight would change

These hypothetical routes assume free advance knowledge of Adaptive’s outcomes. Sending all 47 rejected drafts straight to Astra would save 46.17% with 485 correct and a 343 ms p90 improvement (upper change −34 ms). Also diverting the five accepted errors would save 45.03% with 489 correct. Its 324 ms improvement still had a +10 ms upper bound. These scenarios describe where time went. Neither is a deployable rule.

## Eight collections reused the same 500 issues

These are selected comparisons against each round’s own Astra control. The two Predictive rows share one collection. The offline replay above added no calls. Comparing percentages across collections mixes changes in sampling and runtime with changes in routing.

| Collection and example | Estimated savings | Correct vs Astra | p90 change |
|---|---:|---:|---:|
| Initial draft | Incomplete cost records | 457 vs 488 | +15,519 ms |
| Lower concurrency, draft | 90.24% | 461 vs 487 | +9,741 ms |
| Lightweight worker, format check | 88.96% | 470 vs 488 | −1,483 ms |
| Early cutoff | 88.69% | 472 vs 487 | −1,537 ms |
| Text support check | 25.43% | 487 vs 487 | +1,129 ms |
| Predictive, thinking off | 44.43% | 478 vs 487 | +185 ms |
| Predictive, thinking on | 39.41% | 487 vs 487 | +1,054 ms |
| Adaptive, first collection | 40.74% | 482 vs 486 | +1,084 ms |
| Forecast | 31.17% | 484 vs 487 | −61 ms |

The text support check used shared direct answers. Its savings fell to 17.16% with separate direct answers. Starting with Predictive, the main comparison used independent direct answers. The initial collection lacks complete usage records, so we omit its savings.

## What the task measures

We sampled 100 issues from each of five software families (Django, SymPy, data science, plotting and astronomy, and developer tools) in the [SWE-bench test split](https://huggingface.co/datasets/SWE-bench/SWE-bench/tree/c6fe717fd7a4c3ac1daa4055a4fd082c6a1d28a2). Each question asked which of six historical change excerpts matched an issue. Distractors came from the same repository. Every seventh question within each family omitted the actual fix, giving 70 NONE answers. An exact label match earned a pass. Repeated exposure and potential training overlap limit generalization. This exercise measures historical fix selection. It provides no SWE-bench resolution score, patch execution test or estimate of everyday productivity.

The final collection balanced call order with 12 issues in flight, tools disabled and a 4,096-token cap for both DSV4.1 modes. We added launch-to-exit durations, local routing and checking time, and sequential fallback under a cumulative 90-second deadline. The p90 is the 450th sorted time. Actual production queueing could differ.

At the frozen [public rates](../../tokenmaxx/pricing.py), each million uncached input, cached input and output tokens cost $8, $0.40 and $40 for Astra, respectively. The Token Factory Flash 1017 proxy for dedicated DSV4.1 cost $0.30, $0.006 and $1.20 respectively. Each route pays only for attempts it uses. The full 2,000-call comparison cost an estimated $28.52 including unused alternatives. Actual invoice savings remain unknown.

## What you can verify

Run from the repository root with Python 3.12 or newer.

```sh
python3 -B -m benchmarks.runner.issues
```

The [checker](../../benchmarks/runner/issues.py) validates the summary, reconciles the paired counts, computes savings as one minus route cost divided by reference cost, subtracts p90 times and recomputes exact loss bounds. Costs are billionths of a US dollar, times are milliseconds and fractions use a 0 to 1 scale. Hindsight savings are rounded to four decimal places.

The published data omit prompts, issue identifiers, responses, individual times and usage records. The totals alone cannot regenerate calls, regrade answers, refit the routers or reproduce bootstrap limits. The [scripted benchmark](../../benchmarks/README.md) exercises the scoring pipeline on a separate synthetic dataset.
