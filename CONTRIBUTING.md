# How to contribute

Start with a synthetic example that a reader can run offline. Use the [privacy checklist](PRIVACY.md) before sharing files or opening an issue.

1. Describe the proposed route, control, unit of comparison and expected failure mode. For new experiments, freeze the decision rule, cost assumptions, deadline and exclusions before collection.
2. Keep all failed attempts in the accounting. Report total cost, cost per pass, completion, quality and end-to-end latency alongside uncertainty. Label shared-control replays and newly measured comparisons separately.
3. Use fictional test inputs. Add regression checks for the behavior you change. Preserve earlier study assumptions when adding new price cards or recipes.
4. Run the commands below from a source checkout. Update the release list for new public files. Change a data digest only after inspecting the complete proposed snapshot.

```sh
python3 -B -m unittest discover -s tests
python3 -B -m benchmarks.runner.report --check
python3 -B tools/release.py
```

The project uses the [MIT license](LICENSE). Submit only material you have permission to share.
