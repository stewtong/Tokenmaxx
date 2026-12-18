# Tokenmaxx

[![Offline checks](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml/badge.svg)](https://github.com/stewtong/Tokenmaxx/actions/workflows/check.yml) [![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Measure the cost of a passing answer.** Tokenmaxx compares model routing strategies on matched tasks, including the cost of reviews, retries and fallback. Its local dashboard shows estimated savings alongside quality and p90 response time. It evaluates routes offline. Your inference client handles live traffic.

[Explore Token Cup](https://stewtong.github.io/Tokenmaxx/#cup) · [Replay the public benchmark](https://stewtong.github.io/Tokenmaxx/#replay) · [See the award rules](https://stewtong.github.io/Tokenmaxx/#rules) · [Try synthetic usage](https://stewtong.github.io/Tokenmaxx/#overview)

**[Issues 500](research/issues500/README.md) · Adaptive saved an estimated 45.62% ($6.49) and missed the Cup.** It selected the correct historical fix on 485 of 500 issues against Astra’s 487. Its p90 time rose 599 ms. Forecast avoided 30 fallbacks and saved 31.17%, but got 484 correct. Its 61 ms speed gain still allowed a 397 ms slowdown at the 99% upper bound.

[Compare the routes](https://stewtong.github.io/Tokenmaxx/#cup) on the same measured calls. Hold direct Astra calls fixed to see why the offline correctness predictor’s estimated savings shrink from 8.83% to 2.97%. These public-price estimates cover repeated multiple-choice tasks derived from SWE-bench. They cannot predict invoice savings, patch-writing performance or results on new work.

[![Token Cup showing savings, lost passes and p90 time side by side](docs/token-cup.png)](https://stewtong.github.io/Tokenmaxx/#cup)

## Check the Issues 500 results

From a source checkout with Python 3.12 or newer, run `python3 -B -m benchmarks.runner.issues`. It checks the [numeric summary](research/issues500/summary.json) and recalculates savings, time changes and lost-pass bounds. The report explains [which measurements need the original records](research/issues500/README.md#what-you-can-verify).

## Run a separate synthetic benchmark

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.0 tokenmaxx benchmark
```

This offline simulation uses 500 generated tasks, six routes and 3,000 scripted calls. It tests the scoring rules without API keys. It earns no awards. The [protocol](benchmarks/protocol.md) explains how to export every record, check the published scorecard or register new comparisons with your own prices.

**Token Cup** requires a savings lower bound above 15.1%, upper bounds below 2% for lost passes and 1% for lost completions, no p90 slowdown and no critical errors. **Performance Cup** also requires evidence of better quality and faster responses. The ten original studies keep their original rules. The public counts let anyone verify why even a perfect candidate could not win the five open-ended studies under those rules.

## Run locally

With [uv](https://docs.astral.sh/uv/) and Git on macOS or Linux, run

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx tokenmaxx
```

Tokenmaxx looks for the last 30 days of Codex usage in `$CODEX_HOME/sessions` or `~/.codex/sessions`. It opens a local HTML report with usage by provider and public-rate estimates. The overview starts on the last 30 days. If there are no usable sessions, it shows a fictional Cup example. Add `--no-open` to print the path. No model keys or server required.

To keep the command installed, run

```sh
uv tool install git+https://github.com/stewtong/Tokenmaxx
```

You can also run `python3 -B -m tokenmaxx` from a checkout with Python 3.12 or newer and the system time zone database. For compressed `.jsonl.zst` sessions, use Python 3.14 with Zstandard support or install the optional `zstd` extra on Python 3.12–3.13. The [local guide](docs/guide.md) covers export formats, personal imports and sealed trials.

## Compare your own workflows

```sh
tokenmaxx cup
```

Open the printed CSV template and save a copy as `pairs.csv`. Give both models the same tasks. Use one row per task with both USD costs, pass grades (1 or 0) and elapsed times in milliseconds. Include retries, reviews and fallbacks. Then run

```sh
tokenmaxx cup pairs.csv --baseline Direct --candidate Reviewed
```

The report shows savings, cost per pass, lost and gained passes, and the change in 90th-percentile time. You supply the results. A small sample can reveal tradeoffs, but cannot establish parity or earn a research Cup.

## Bring a usage export

| Source | Command |
|---|---|
| Codex | `tokenmaxx` |
| Claude Code | `tokenmaxx claude session.jsonl` |
| Cursor | `tokenmaxx cursor usage.csv` |
| OpenCode | `tokenmaxx opencode session.json` |
| Other tools | `tokenmaxx csv usage.csv` |

Exports show supplied costs where available. Usage counts alone cannot establish savings on matched work. Check the [supported columns](docs/guide.md#usage-exports) before importing.

## Earlier research and limitations

In five experiments on 500 open-ended tasks, no tested route met all the cost, quality and speed requirements. DSV4.1 with a simple format check saved 94.7% on one sample, but 16 fewer answers passed. On a different sample, adding a Sol review and Astra fallback cost 4.8% more than Astra alone and added 12.67 seconds at the 90th percentile.

Those are public-rate estimates on short tasks. The [research archive](research/README.md) explains the limits and includes the negative results.

- [Results for ten earlier studies](research/results/README.md) and [machine-readable aggregates](research/results/studies.json)
- [Routing rules and study designs](research/experiments/README.md)
- [Measurement and statistical methods](research/methodology.md)
- [Public tasks and offline scoring](benchmarks/README.md)

## Verify a checkout

```sh
python3 -B -m benchmarks.runner
python3 -B -m benchmarks.runner.report --check
python3 -B -m benchmarks.runner.ceiling
python3 -B -m tokenmaxx benchmark --check benchmarks/public-dataset/scorecard.json
python3 -B -m unittest discover -s tests
```

The first command checks fictional examples. The second reconciles the published totals and scoring table. The original source material and individual answers stay private. Installing the package with `python3 -m pip install .` provides the `tokenmaxx` command. Run the research tools from the source checkout.

## Keep your records local

Store personal imports, databases and screenshots outside the checkout. The [privacy guide](PRIVACY.md) explains what to exclude from contributions. Use the [contribution guide](CONTRIBUTING.md) to propose a new test.

[MIT license](LICENSE)
