# Run a benchmark offline

For the current six-route benchmark, start with the [Token Cup protocol](protocol.md). The commands below cover earlier fixtures and the original ten studies.

The public runner exports prompts and grades responses. It never contacts a provider. From the checkout, run

```sh
python3 -B -m benchmarks.runner
python3 -B -m benchmarks.runner prompts --track exact
python3 -B -m benchmarks.runner prompts --track review
```

The exact track generates 30 fictional issue histories with [independent final-state keys](../tokenmaxx/match.py). Each answer is a JSON array with the sorted open IDs and their total points. The review track uses [five fictional drafts](public-dataset/examples.json) covering the study workflows. All five have a matching quotation, but three contain mistakes.

To score model output, supply a single JSON array on standard input with one parsed answer per prompt in order. Use `null` for failures. For example, this is the reference response set for the review fixtures.

```sh
printf '%s\n' '[{"verdict":"unsupported"},{"verdict":"pass"},{"verdict":"behavior"},{"verdict":"pass"},{"verdict":"number"}]' | python3 -B -m benchmarks.runner grade --track review
```

The [grader](graders/checks.py) matches the exact JSON value, including the review reason. An alternative plausible rejection reason can score zero. The reference example checks wiring and does not measure a model. Keep any real outputs outside the checkout. A new paid comparison requires a separate collector and [local recording](../docs/guide.md).

## Reproduce the tables

```sh
python3 -B -m benchmarks.runner.report --check
python3 -B -m benchmarks.runner.report
```

The first command checks the [published data](../research/results/studies.json) against the scorecard, including workflow counts, costs and fallback accounting. The second prints the Markdown table. Neither command reads local usage data.

For a custodian with all ten original sealed studies, `python3 -B -m benchmarks.runner.archive --help` lists the input directories and the local solver file. The archive command replays the scorers and compares the resulting numeric projection with the public file. Use `--output` only with a new private destination. Inspect a new summary before publishing. No private recordings are supplied.
