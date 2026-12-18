# Token Cup research

**[Issues 500](issues500/README.md)** compares DSV4.1 routing with direct Astra on 500 public issues. Adaptive saved an estimated 45.62% at public rates, lost six passes and gained four and added 599 ms at p90. No route cleared all checks. [Explore the controls](https://stewtong.github.io/Tokenmaxx/#cup) or [check the aggregate data](issues500/summary.json).

## Ten earlier studies

These ten studies retain their original award rules. The [0.3.0 protocol](../benchmarks/protocol.md) adds a separate public replay, fresh registration and a reproducible check of the original statistical limits.

**No tested route established savings without a quality or speed tradeoff on the open-ended tasks.** The archive covers a six-task synthetic pilot and nine studies on 760 tasks drawn from real workflows. The same task can have several runs. Replays reuse measurements.

| Question | Evidence |
|---|---|
| How much did each route cost and how many answers passed? | [Scorecard](results/README.md) |
| Which mistakes did review and fallback prevent? | [Findings](findings.md) |
| Which models ran, in what order, on which tasks? | [Experiment register](experiments/README.md) |
| How were savings and uncertainty calculated? | [Methods](methodology.md) |
| How far do the findings generalize? | [Limitations](limitations.md) |
| What can I reproduce? | [Public benchmark](../benchmarks/README.md) and [aggregate results](results/studies.json) |

The early trials used tasks with exact answer keys. The final five studies used fresh open-ended tasks, a blind AI grader and a direct Astra control for each task. Compare the two routes within a row. Different studies used different samples.

The December 17, 2026 snapshot preserves the rate assumptions used in the experiments. All costs are estimates in US dollars. No historical personal usage is included.
