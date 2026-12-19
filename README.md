# Tokenmaxx | Token Cup

[![Offline checks](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml/badge.svg)](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml) [![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Does a cheaper model still save money after retries?** Token Cup is the offline LLM routing benchmark in Tokenmaxx. Give it a CSV of two model runs on the same tasks. It compares cost per passing answer, accuracy and p90 latency.

You supply the grades, costs and timings. The CLI builds a local HTML report without calling a model or uploading your results.

[Explore Token Cup](https://stewtong.github.io/Tokenmaxx/#cup) · [Try the sample](#try-the-sample) · [Worked examples](#compare-saved-llm-runs) · [For AI agents](#for-ai-agents)

## Why saving 45.62% wasn’t enough

A route has to save more than 15.1% and meet [quality and speed requirements](benchmarks/protocol.md#the-two-awards) to win Token Cup.

In [Issues 500](research/issues500/README.md), models chose a historical fix for each of 500 SWE-bench issues or answered “none.” Adaptive sent some issues to DSV4.1 and called Astra if a draft failed a local check. The rest went straight to Astra.

At public token rates, Adaptive cost $7.73 against $14.22 for Astra alone. That saved **$6.49 across 500 issues**. Adaptive lost six passes and gained four, finishing with **485 correct against Astra’s 487**. The time to finish 90% of responses (p90) rose by **599 ms**.

[![Token Cup comparing Adaptive, Forecast and the offline correctness predictor on savings, correct answers and p90 latency](docs/token-cup.png)](https://stewtong.github.io/Tokenmaxx/#cup)

No route won. We reconstructed each route from measured calls on the same issues across rounds. This tests fix selection. It can’t predict patch-writing performance or savings on your bill.

## Try the sample

Run Token Cup from [stewtong/Tokenmaxx](https://github.com/stewtong/Tokenmaxx) with [uv](https://docs.astral.sh/uv/) and Git on macOS or Linux. This one-off command uses fictional data. It needs no API keys and leaves your browser closed.

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.0 tokenmaxx cup --no-open
```

Expect `40.0% less` and paths to the starter CSV and HTML report. Omit `--no-open` to see the report in your browser.

| Four fictional tasks | Baseline | Candidate |
|---|---:|---:|
| Total cost | $0.20 | $0.12 |
| Passed | 4/4 | 3/4 |
| Cost per pass | $0.05 | $0.04 |
| p90 time | 5.6 s | 4.9 s |

The candidate costs **40% less overall**. It also misses one task. Divide each total by the number of passes and the savings drop to **20% per pass**.

## Compare saved LLM runs

[Try three worked examples](https://stewtong.github.io/Tokenmaxx/#examples) or [run them locally](docs/examples.md). Each uses fictional data.

| Question | What the comparison shows |
|---|---|
| [Does model fallback save money?](docs/examples.md#count-both-calls) | Two retries cut the savings from a projected 70% to 20%. All four tasks pass. |
| [Which run costs less per correct answer?](docs/examples.md#compare-saved-results) | A 20% cut in spend raises cost per pass from 10 cents to 10.67 cents when one answer fails. |
| [Did the model get slower?](docs/examples.md#check-for-a-latency-regression) | Eight of ten answers arrive faster, yet p90 latency rises from 1 to 2.4 seconds. |

## Run locally

Run both lines in the same shell. The second puts the installed CLI on `PATH`, even when `uv` warns that the directory is missing.

```sh
uv tool install git+https://github.com/stewtong/Tokenmaxx@v0.4.0
export PATH="$(uv tool dir --bin):$PATH"
```

If a new terminal reports `command not found: tokenmaxx`, repeat the `export` line. The [agent quickstart](#for-ai-agents) skips this setup.

### Analyze your AI usage

Run `tokenmaxx` to see token usage and estimated spend by provider for the last 30 days of Codex sessions. It looks in `$CODEX_HOME/sessions` or `~/.codex/sessions`. If it finds no sessions, it shows the fictional example.

| Local file | Import command |
|---|---|
| Claude Code | `tokenmaxx claude session.jsonl` |
| Cursor | `tokenmaxx cursor usage.csv` |
| OpenCode | `tokenmaxx opencode session.json` |
| Other tools | `tokenmaxx csv usage.csv` |

You can also import a Claude Code, Cursor or OpenCode export. The dashboard shows spend when the export includes costs. Measuring savings requires results on the same tasks. [Explore the dashboard with fictional usage](https://stewtong.github.io/Tokenmaxx/#overview). See [supported export formats](docs/guide.md#usage-exports) and [compressed Codex sessions](docs/guide.md#compressed-sessions).

### Compare your own workflows

To compare models or test an LLM routing change, run `tokenmaxx cup` to get the CSV template. Save a copy as `pairs.csv` outside the checkout. Replace the sample rows with your results, one row per task. Use the same grading rule for both routes and include the full time and cost of failed attempts.

```sh
tokenmaxx cup pairs.csv --baseline Direct --candidate Reviewed
```

A **lost pass** means only the baseline succeeded. A **new pass** means only the candidate succeeded. Awards require a [registered trial](benchmarks/protocol.md#register-fresh-tasks-and-collect-results).

## For AI agents

With Python 3.12+, uv and Git, run this block in one shell. The first scores four fictional tasks. The second checks the CSV importer using those same rows. Neither reads your Codex sessions.

```sh
OUT="$(mktemp -d)"
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.0 tokenmaxx cup --no-open --out "$OUT"
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.0 tokenmaxx cup "$OUT/sample/pairs.csv" --no-open --out "$OUT"
```

Check both exit codes and look for `40.0% less` in stdout. Under `$OUT`, verify `sample/index.html`, `sample/pairs.csv` and `comparison/index.html`. The second run says “Private comparison” because it read a file. The rows are still fictional.

For a [matched comparison](docs/guide.md#compare-your-own-models), keep the exact CSV header below. Supply unique task IDs, nonnegative USD costs, 1 for pass or 0 for fail, and positive integer milliseconds. The baseline total must be positive.

```csv
task,baseline_usd,candidate_usd,baseline_pass,candidate_pass,baseline_ms,candidate_ms
```

To score your own results, replace `"$OUT/sample/pairs.csv"` with your CSV path. For an authorized Codex usage report, [install the CLI](#run-locally) and run `tokenmaxx --no-open --out "$OUT"`. Verify the printed path ends in `personal/index.html`. A successful exit with `sample/index.html` means the CLI fell back to fictional data.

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
