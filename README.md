# Tokenmaxx

Tokenmaxx is an offline dashboard for model usage, estimated token costs and matched routing experiments. **Token Cup** compares the cost of getting an answer you can use, how often each route passes review and how long you wait.

[Open the live demo](https://stewtong.github.io/Tokenmaxx/) with fictional usage or [explore Token Cup](https://stewtong.github.io/Tokenmaxx/#cup) with the published results from all ten studies.

## Run the fictional demo locally

Use Python 3.12 or later on macOS or Linux with the system time zone database. From the source checkout, run

```sh
python3 -B -m tokenmaxx demo
```

Open the printed HTML file and select **Token Cup**. The demo uses fictional data and needs no API keys or server. The [local guide](docs/guide.md) covers personal imports, recording trials and scoring sealed runs. The library has no runtime dependencies outside the Python standard library.

## Can a cheaper model preserve quality and speed?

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
