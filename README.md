# Tokenmaxx

[![Offline checks](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml/badge.svg)](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml) [![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Find out what a correct answer costs.** Tokenmaxx is a local dashboard and CLI for tracking token usage and comparing LLMs. Give it results from the same tasks, including retries and fallback calls. See how much you saved and what happened to accuracy and speed.

[Explore Token Cup](https://stewtong.github.io/Tokenmaxx/#cup) · [Try the sample](#try-the-sample) · [Analyze your usage](#run-locally) · [For AI agents](#for-ai-agents)

## Token Cup

Token Cup rewards model routing strategies that save more than 15.1% and meet [strict quality and speed requirements](benchmarks/protocol.md#the-two-awards). **Our Adaptive route saved an estimated 45.62% and still missed the Cup.**

In [Issues 500](research/issues500/README.md), models chose a historical fix for each of 500 SWE-bench issues or answered “none.” Adaptive sent some issues to DSV4.1 and called Astra if a draft failed a local check. The rest went straight to Astra.

At public token rates, Adaptive saved **$6.49 across 500 issues** ($7.73 vs $14.22). It missed six issues Astra got right and picked the right fix on four that Astra missed. The final score was **485 correct for Adaptive and 487 for Astra**. The time to finish 90% of responses (p90) rose by **599 ms**.

[![Token Cup comparing Adaptive, Forecast and the offline correctness predictor on savings, correct answers and p90 latency](docs/token-cup.png)](https://stewtong.github.io/Tokenmaxx/#cup)

No route won. We reconstructed each route from measured calls on the same issues across rounds. This tests fix selection. It can’t predict patch-writing performance or savings on your bill.

## Try the sample

With [uv](https://docs.astral.sh/uv/) and Git on macOS or Linux, open a fictional comparison without API keys or access to your sessions.

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.0 tokenmaxx cup
```

| Four fictional tasks | Baseline | Candidate |
|---|---:|---:|
| Total cost | $0.20 | $0.12 |
| Passed | 4/4 | 3/4 |
| Cost per pass | $0.05 | $0.04 |
| p90 time | 5.6 s | 4.9 s |

The candidate costs **40% less overall**. It also misses one task. Divide each total by the number of passes and the savings drop to **20% per pass**.

## Run locally

The `uvx` command runs once. Install the CLI for the remaining examples.

```sh
uv tool install git+https://github.com/stewtong/Tokenmaxx@v0.4.0
```

### Analyze your AI usage

Run `tokenmaxx` to open a local HTML report covering the last 30 days of Codex usage. It looks in `$CODEX_HOME/sessions` or `~/.codex/sessions`. If it finds no sessions, it shows the fictional example.

| Local file | Import command |
|---|---|
| Claude Code | `tokenmaxx claude session.jsonl` |
| Cursor | `tokenmaxx cursor usage.csv` |
| OpenCode | `tokenmaxx opencode session.json` |
| Other tools | `tokenmaxx csv usage.csv` |

Usage reports show where your tokens went. Measuring savings requires results on the same tasks. [Explore the dashboard with fictional usage](https://stewtong.github.io/Tokenmaxx/#overview). See [supported export formats](docs/guide.md#usage-exports) and [compressed Codex sessions](docs/guide.md#compressed-sessions).

### Compare your own workflows

Run `tokenmaxx cup` to get the template. Save a copy as `pairs.csv` outside the checkout. Replace the sample rows with your results, one row per task. Use the same grading rule for both routes and include the full time and cost of failed attempts.

```sh
tokenmaxx cup pairs.csv --baseline Direct --candidate Reviewed
```

A **lost pass** means only the baseline succeeded. A **new pass** means only the candidate succeeded. Awards require a [registered trial](benchmarks/protocol.md#register-fresh-tasks-and-collect-results).

## For AI agents

Use Python 3.12+ and the [installed CLI](#run-locally) or substitute `python3 -B -m tokenmaxx` from a checkout.

```sh
OUT="$(mktemp -d)"
tokenmaxx cup --no-open --out "$OUT"
```

Expect `40.0% less` in stdout and two files under `$OUT` named `sample/index.html` and `sample/pairs.csv`. `--no-open` keeps the browser closed.

For a [matched comparison](docs/guide.md#compare-your-own-models), keep the exact CSV header below. Supply unique task IDs, nonnegative USD costs, 1 for pass or 0 for fail, and positive integer milliseconds. The baseline total must be positive.

```csv
task,baseline_usd,candidate_usd,baseline_pass,candidate_pass,baseline_ms,candidate_ms
```

Test the importer with the sample, then substitute your CSV path.

```sh
tokenmaxx cup "$OUT/sample/pairs.csv" --no-open --out "$OUT"
```

Expect exit code 0 and `$OUT/comparison/index.html`.

For Codex usage, run `tokenmaxx --no-open --out "$OUT"`. Verify the printed path ends in `personal/index.html`. A successful exit with `sample/index.html` means the CLI fell back to fictional data.

## Research and reproducibility

| Evidence | What you can verify |
|---|---|
| [Issues 500](research/issues500/README.md) · [JSON](research/issues500/summary.json) | Recalculate savings, p90 changes and lost-pass bounds from the published totals. The original answers and per-task measurements stay private. |
| [Synthetic benchmark](benchmarks/protocol.md) · [JSON](benchmarks/public-dataset/scorecard.json) | Run `tokenmaxx benchmark` to test scoring with 500 generated tasks and 3,000 scripted calls. This simulation cannot earn a Cup. |
| [Ten earlier studies](research/README.md) · [JSON](research/results/studies.json) | Compare each route with its own baseline under the original rules. |

From the root of a source checkout, check the Issues 500 arithmetic and run the tests.

```sh
python3 -B -m benchmarks.runner.issues
python3 -B -m unittest discover -s tests
```

## Privacy and contributions

Reports embed their data. Keep personal HTML, databases, CSVs and screenshots out of Git and CI artifacts. Use fictional data in bug reports.

[Privacy guide](PRIVACY.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
