# What did verification buy?

**Astra alone remains the reference choice for these open-ended tasks when quality and speed both matter.** The [scorecard](results/README.md) shows each cost, pass count and latency against that study's own control. All five open-ended routes passed fewer answers than their controls.

## Where the targets came from

The first workflow selection saved 29.0% on the 30 tasks used to choose it. It saved 21.3% on 30 new tasks. The holdout's 95% interval ran from a 0.8% cost increase to 38.8% savings.

Daily saved 26.6% on its primary comparison. Holding unchanged Astra responses fixed reduced that estimate to 17.9%. That replay motivated the 18% target. Verified then saved 96.1% on exact-answer tasks. A local solver also answered all 100 correctly with zero model calls. Its calculation time excludes input preparation.

The first open-ended study saved 94.7%, but the route passed 83 tasks against Astra's 99. A latency-only replay matched 99 passes and saved 15.1%. That became a fixed target for later studies. The next latency-only replay passed 96 against 100. The original observation did not consistently hold across samples.

## Which mistakes triggered Astra?

| Check | DSV drafts | Bad drafts caught by all checks | Bad drafts missed | Good drafts replaced | Astra corrections |
|---|---:|---:|---:|---:|---:|
| Guarded | 38 | 4 of 10 | 6 | 2 | 3 |
| DSV self-review | 100 | 18 of 37 | 19 | 5 | 18 |
| Sol review | 100 | 30 of 33 | 3 | 22 | 30 |

These counts include the local checks. The DSV reviewer caught 16 of 35 flawed drafts it saw. Sol caught 29 of 32. Different task samples prevent a causal comparison of the two reviewers. A separate assessment of rejected drafts supplied the diagnostic labels.

## Why the Sol route cost more

Astra alone cost $2.4572 on 100 tasks. The candidate spent $0.1026 on 100 drafts, $1.0177 on 99 reviews and $1.4540 on 52 fallback calls. Using unrounded totals, the route cost $2.5744, or 4.8% more. The 95% savings interval spans zero and ends at 12.0%, below the 15.1% target.

Astra alone passed three tasks the candidate missed. The candidate passed one Astra missed. The exploratory two-sided paired test gave p = 0.625. Those four disagreements cannot establish equal quality. The p90 slowdown was 12.674 seconds with a 95% interval from 11.588 to 13.601 seconds.

The time penalty and missed savings target persist regardless of the grader's decisions. Read the [limitations](limitations.md) before applying the pass counts elsewhere.
