# Tokenmaxx | Token Cup

[![Offline checks](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml/badge.svg)](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml) [![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Does a cheaper model still save money after retries?** Tokenmaxx is a local CLI for tracking model usage and comparing costs. Give its offline benchmark, Token Cup, a CSV of two model runs on the same tasks. It compares cost per passing answer, accuracy and p90 latency.

You supply the grades, costs and timings. The CLI builds a local HTML report without calling a model or uploading your results.

[Explore Token Cup](https://stewtong.github.io/Tokenmaxx/#cup) · [Try the sample](#try-the-sample) · [Worked examples](#compare-saved-llm-runs) · [For AI agents](#for-ai-agents)

## Why saving 45.62% wasn’t enough

A route is the rule that decides which model answers each task and when to try another. To earn a Token Cup award, a route must save more than 15.1% and meet [quality and speed requirements](benchmarks/protocol.md#the-two-awards).

In [Issues 500](research/issues500/README.md), models chose a historical fix for each of 500 SWE-bench issues or answered “none.” We reconstructed routes from four measured calls per issue. Adaptive sent some issues to DSV4.1 and called Astra if a draft failed a local check. The rest went straight to Astra.

At [public token rates](tokenmaxx/pricing.py), Adaptive cost an estimated $7.73 against $14.22 for Astra alone. That’s **$6.49 across 500 issues**, or 45.62% using [unrounded costs](research/issues500/summary.json). Adaptive lost six passes and gained four, finishing with **485 correct against Astra’s 487**. The time to finish 90% of responses (p90) rose by **599 ms**.

[![Token Cup comparing Adaptive, Forecast and the offline correctness predictor on savings, correct answers and p90 latency](docs/token-cup.png)](https://stewtong.github.io/Tokenmaxx/#cup)

None of the routes earned an award. Adaptive exceeded the limit of zero p90 slowdown. Its 99% upper bound on lost passes was 2.89%, above the 2% limit. This tests fix selection. It can’t predict patch-writing performance or savings on your bill.

## Try the sample

Run Token Cup from [stewtong/Tokenmaxx](https://github.com/stewtong/Tokenmaxx) with [uv](https://docs.astral.sh/uv/) and Git on macOS or Linux. This one-off command uses fictional data. It needs no API keys and leaves your browser closed.

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.1 tokenmaxx cup --no-open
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
uv tool install git+https://github.com/stewtong/Tokenmaxx@v0.4.1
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

### Inspect a tf-fanout batch

[tf-fanout](https://github.com/stewtong/tf-fanout) runs file reviews in parallel. Before sending jobs to workers, it checks model availability with a short request called a probe. Tokenmaxx estimates the cost of those probes and jobs and shows failed checks before a switch to another model.

We tested tf-fanout 0.2.0 with Tokenmaxx 0.5.0 from source. The pinned sample above predates the importer. Follow the [quickstart](https://github.com/stewtong/tf-fanout#quickstart) with `--export-usage`. The live step requires a Nebius Token Factory key and sends two sample files to a model. Charges may apply. From the directory containing `.tf-fanout`, run this with uv, Git and Python 3.12 or later.

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx@main tokenmaxx fanout --runs .tf-fanout --no-open
```

Open the printed HTML file. Each batch shows wall time, jobs ready for review, failed probes and the share of calls Tokenmaxx could price. Expand **Attempts** for individual timings and token counts. The importer reads local `run-*/usage.jsonl` files and skips runs without an export. You can also pass a single run directory to `--runs`.

**Cost per pass requires grades.** After checking the answers, add `--grades /path/to/grades.csv` to the command. Replace the example batch ID with the one under **Attempts**. Number jobs in the order of the `--job` arguments, starting at one. In this example only the first answer passed.

```csv
batch,job,passed
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa,1,1
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa,2,0
```

Grade only **Complete** batches, where every planned job has a [recorded status](https://github.com/stewtong/tf-fanout/blob/main/docs/reference.md#review-results-and-handle-interruptions). Include every job. Use `1` for a `REVIEW` answer you verified and `0` for incorrect, held or skipped jobs.

A [list price estimate](tokenmaxx/pricing.py) requires a recognized model and reported input, output and cache hits. OpenAI estimates also require an explicit zero for cache writes.

When all calls have prices and at least one answer passes, Tokenmaxx divides the completed batch’s estimated cost by its passes. That includes probes and failed calls. The report excludes work your coding agent does to plan jobs or check the answers. To measure savings, compare the same tasks with the same grading rule and include coordinator costs on both sides.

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
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.1 tokenmaxx cup --no-open --out "$OUT"
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.1 tokenmaxx cup "$OUT/sample/pairs.csv" --no-open --out "$OUT"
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
