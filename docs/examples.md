# Compare two LLM runs from a CSV

[Open the examples in Token Cup](https://stewtong.github.io/Tokenmaxx/#examples) or [install Tokenmaxx](../README.md#run-locally). Save each CSV below under the indicated name in a scratch directory outside the checkout. Run the commands there. Each command writes a separate HTML report. Add `--no-open` to skip the browser.

These fictional examples use the same tasks and grading rule on both sides. The CLI labels any imported file “Private comparison.” It reads your grades and timings locally. Small examples illustrate the arithmetic and cannot earn a Cup.

## Count both calls

Suppose a direct call costs 10 cents. A small model costs 3 cents and finishes two of four tasks on its own. Tasks 2 and 4 need the direct model as well. Each of those tasks costs 13 cents and takes 1,400 ms from the first request to the final answer.

Save as `fallback.csv`.

```csv
task,baseline_usd,candidate_usd,baseline_pass,candidate_pass,baseline_ms,candidate_ms
1,0.10,0.03,1,1,1000,400
2,0.10,0.13,1,1,1000,1400
3,0.10,0.03,1,1,1000,400
4,0.10,0.13,1,1,1000,1400
```

```sh
tokenmaxx cup fallback.csv --baseline Direct --candidate Fallback --out fallback
```

Counting only the first calls would put spend at 12 cents, a 70% saving. The full route costs 32 cents against 40 cents. **You save 20% with four passes on both sides, but p90 rises by 400 ms.**

## Compare saved results

Join two saved evaluations by task ID. Check that each ID occurs once in each run before combining the columns. Keep failures. If an answer fails, you still paid for the attempt.

Save as `saved.csv`.

```csv
task,baseline_usd,candidate_usd,baseline_pass,candidate_pass,baseline_ms,candidate_ms
1,0.10,0.08,1,1,1000,900
2,0.10,0.08,1,0,1000,900
3,0.10,0.08,1,1,1000,900
4,0.10,0.08,1,1,1000,900
```

```sh
tokenmaxx cup saved.csv --baseline Original --candidate Smaller --out saved
```

The smaller model spends 32 cents and fails task 2. Divide 32 cents by three passes for **10.67 cents per pass**, rounded. The original costs 40 cents for four passes, or 10 cents each. The smaller model costs 20% less overall and about 6.7% more per pass.

## Check for a latency regression

Measure elapsed time through the final answer, including verification and retries. Save as `latency.csv`.

```csv
task,baseline_usd,candidate_usd,baseline_pass,candidate_pass,baseline_ms,candidate_ms
1,0.10,0.06,1,1,1000,600
2,0.10,0.06,1,1,1000,600
3,0.10,0.06,1,1,1000,600
4,0.10,0.06,1,1,1000,600
5,0.10,0.06,1,1,1000,600
6,0.10,0.06,1,1,1000,600
7,0.10,0.06,1,1,1000,600
8,0.10,0.06,1,1,1000,600
9,0.10,0.06,1,1,1000,2400
10,0.10,0.06,1,1,1000,2400
```

```sh
tokenmaxx cup latency.csv --baseline Original --candidate Optimized --out latency
```

All ten answers pass and spend falls 40%. The median improves from 1,000 to 600 ms. Sort the ten times from fastest to slowest and take the ninth for p90. **The slower two answers push p90 from 1,000 to 2,400 ms.**

For your own evaluation, replace the fictional rows with [matched results](guide.md#compare-your-own-models). Use total USD per task, a final grade of 1 or 0 and elapsed time in whole milliseconds. Keep the CSV and report private.
