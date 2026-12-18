# Token Cup results

Each cell with two numbers lists Astra alone first, then the candidate. Cost includes all attempts at the study rates. Negative savings mean the candidate cost more. The 90th percentile (p90) is the time by which 90% of responses finished.

See the [study designs](../experiments/README.md) for routing rules and [methods](../methodology.md) for uncertainty and units. All measurements come from [studies.json](studies.json).

## Fresh comparisons

| Study | Pairs | Cost (USD) | Savings | 95% interval | Passed | p90 (s) | Cost per pass (USD) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Holdout | 60 | 1.2156 / 0.9564 | 21.3% | -0.8% to 38.8% | 60 / 60 | 7.076 / 6.971 | 0.02026 / 0.01594 |
| Daily | 100 | 2.2934 / 1.6829 | 26.6% | 2.4% to 44.4% | 100 / 100 | 7.013 / 7.065 | 0.02293 / 0.01683 |
| Verified | 100 | 2.5016 / 0.0965 | 96.1% | 94.3% to 97.4% | 100 / 100 | 7.150 / 6.992 | 0.02502 / 0.00096 |
| Judgment | 100 | 2.8406 / 0.1500 | 94.7% | 91.5% to 96.5% | 99 / 83 | 10.294 / 7.159 | 0.02869 / 0.00181 |
| Selective | 100 | 2.3708 / 1.7278 | 27.1% | 7.6% to 42.5% | 100 / 91 | 10.554 / 9.545 | 0.02371 / 0.01899 |
| Guarded | 100 | 2.6157 / 1.7799 | 32.0% | 20.7% to 42.2% | 98 / 93 | 10.028 / 10.748 | 0.02669 / 0.01914 |
| Self-review | 100 | 2.7474 / 0.8915 | 67.6% | 56.4% to 76.9% | 100 / 81 | 10.019 / 18.501 | 0.02747 / 0.01101 |
| Sol | 100 | 2.4572 / 2.5744 | -4.8% | -23.9% to 12.0% | 99 / 97 | 10.207 / 22.881 | 0.02482 / 0.02654 |

## Pilot, route selection and secondary comparisons

| Study | Pairs | Cost (USD) | Savings | 95% interval | Passed | p90 (s) | Cost per pass (USD) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pilot / DSV alone | 12 | 0.8662 / 0.0046 | 99.5% | n/a | 12 / 12 | 6.677 / 4.657 | 0.07219 / 0.00038 |
| Pilot / DSV + Astra review | 12 | 0.8662 / 1.1165 | -28.9% | n/a | 12 / 12 | 6.677 / 11.795 | 0.07219 / 0.09304 |
| Field / DSV alone | 60 | 2.3514 / 0.0362 | 98.5% | n/a | 60 / 57 | 7.456 / 5.119 | 0.03919 / 0.00063 |
| Field / DSV + Astra review | 60 | 2.3514 / 2.1131 | 10.1% | n/a | 60 / 60 | 7.456 / 12.077 | 0.03919 / 0.03522 |
| Field / Selected on field data | 60 | 2.3514 / 1.6704 | 29.0% | n/a | 60 / 60 | 7.456 / 7.282 | 0.03919 / 0.02784 |
| Holdout / Shared Astra control | 60 | 1.2156 / 0.8925 | 26.6% | n/a | 60 / 60 | 7.076 / 6.825 | 0.02026 / 0.01487 |
| Daily / Shared Astra control | 100 | 2.2934 / 1.8826 | 17.9% | n/a | 100 / 100 | 7.013 / 6.708 | 0.02293 / 0.01883 |
| Daily / DSV alone, both rounds | 200 | 4.3635 / 0.1349 | 96.9% | n/a | 200 / 191 | 7.057 / 5.622 | 0.02182 / 0.00071 |
| Judgment / Latency only | 100 | 2.8406 / 2.4108 | 15.1% | 12.4% to 18.1% | 99 / 99 | 10.294 / 10.062 | 0.02869 / 0.02435 |
| Selective / Latency only | 100 | 2.3708 / 2.0148 | 15.0% | 12.1% to 18.2% | 100 / 96 | 10.554 / 10.297 | 0.02371 / 0.02099 |
| Selective / Operations + latency | 100 | 2.3708 / 1.6209 | 31.6% | 27.1% to 36.2% | 100 / 91 | 10.554 / 10.231 | 0.02371 / 0.01781 |
| Guarded / Latency only | 100 | 2.6157 / 2.3810 | 9.0% | 5.9% to 12.2% | 98 / 95 | 10.028 / 10.028 | 0.02669 / 0.02506 |
| Guarded / Operations + latency | 100 | 2.6157 / 1.7895 | 31.6% | 23.9% to 39.9% | 98 / 93 | 10.028 / 10.179 | 0.02669 / 0.01924 |
| Self-review / Latency only | 100 | 2.7474 / 2.4523 | 10.7% | 4.7% to 16.6% | 100 / 95 | 10.019 / 10.623 | 0.02747 / 0.02581 |
| Self-review / Operations + latency | 100 | 2.7474 / 1.9965 | 27.3% | 20.1% to 34.4% | 100 / 93 | 10.019 / 11.385 | 0.02747 / 0.02147 |
| Sol / Latency only | 100 | 2.4572 / 2.6613 | -8.3% | -13.0% to -4.1% | 99 / 99 | 10.207 / 21.273 | 0.02482 / 0.02688 |
| Sol / Operations + latency | 100 | 2.4572 / 2.8378 | -15.5% | -28.9% to -4.4% | 99 / 100 | 10.207 / 21.947 | 0.02482 / 0.02838 |

Pilot and Field used two observations per task, as did Holdout and the Daily comparison labeled both rounds. Other rows use one pair per task. Rows reuse controls within studies. Do not sum them. A missing interval means this table has no interval for total savings on that comparison.

Run `python3 -B -m benchmarks.runner.report --check` from the checkout to reconcile costs, grades, workflows and fallback counts and check this table for drift.
