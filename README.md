# Tokenmaxx

Compare what two AI workflows cost, how many answers pass review and how long you wait. **Token Cup** puts all three on one leaderboard. The local dashboard runs offline and keeps your usage on your machine.

[Explore Token Cup](https://stewtong.github.io/Tokenmaxx/#cup) · [Try the synthetic dashboard](https://stewtong.github.io/Tokenmaxx/#overview) · [Read the ten studies](research/results/README.md)

[![Token Cup showing 94.7% estimated savings, 16 fewer passes and a 3.13 second improvement in p90 response time](docs/token-cup.png)](https://stewtong.github.io/Tokenmaxx/#cup)

Select **Sol review** on the [leaderboard](https://stewtong.github.io/Tokenmaxx/). The bars split the price into first answers, review and fallback. Switch to **Format check** and compare the lost passes. Each route has its own matched Astra control on a different task sample.

## Run locally

With [uv](https://docs.astral.sh/uv/) and Git on macOS or Linux, run

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx tokenmaxx
```

Tokenmaxx looks for the last 30 days of Codex usage in `$CODEX_HOME/sessions` or `~/.codex/sessions`. It opens a local HTML report with public-rate estimates. If there are no usable sessions, it shows a fictional Cup example. Add `--no-open` to print the path. No model keys or server required.

To keep the command installed, run

```sh
uv tool install git+https://github.com/stewtong/Tokenmaxx
```

You can also run `python3 -B -m tokenmaxx` from a checkout with Python 3.12 or newer and the system time zone database. The [local guide](docs/guide.md) covers export formats, personal imports and sealed trials.

## Run your own Cup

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

## All five open-ended routes lost passes

In five experiments on 500 open-ended tasks, no tested route met all the cost, quality and speed requirements. DSV4.1 with a simple format check saved 94.7% on one sample, but 16 fewer answers passed. On a different sample, adding a Sol review and Astra fallback cost 4.8% more than Astra alone and added 12.67 seconds at the 90th percentile.

Those are public-rate estimates on short tasks. The [research archive](research/README.md) explains the limits and includes the negative results.

- [Results for all ten studies](research/results/README.md) and [machine-readable aggregates](research/results/studies.json)
- [Routing rules and study designs](research/experiments/README.md)
- [Measurement and statistical methods](research/methodology.md)
- [Public tasks and offline scoring](benchmarks/README.md)

## Verify a checkout

```sh
python3 -B -m benchmarks.runner
python3 -B -m benchmarks.runner.report --check
python3 -B -m unittest discover -s tests
```

The first command checks fictional examples. The second reconciles the published totals and scoring table. The original source material and individual answers stay private. Installing the package with `python3 -m pip install .` provides the `tokenmaxx` command. Run the research tools from the source checkout.

## Keep your records local

Store personal imports, databases and screenshots outside the checkout. The [privacy guide](PRIVACY.md) explains what to exclude from contributions. Use the [contribution guide](CONTRIBUTING.md) to propose a new test.

[MIT license](LICENSE)
