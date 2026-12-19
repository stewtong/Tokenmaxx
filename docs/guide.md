# Tokenmaxx | Token Cup

## Run a headless comparison

With uv and Git on macOS or Linux, run the fictional sample without installing a permanent command. Token Cup prints the HTML and CSV paths. Expect `40.0% less` and one fewer pass.

```sh
uvx --from git+https://github.com/stewtong/Tokenmaxx@v0.4.0 tokenmaxx cup --no-open
```

For automation, the [agent quickstart](../README.md#for-ai-agents) also scores the CSV. If you [install the CLI](../README.md#run-locally) and the shell cannot find it, run `export PATH="$(uv tool dir --bin):$PATH"` in that shell.

For the public benchmark, start with the [research archive](../research/README.md). The instructions below describe local evidence you collect yourself. Run the source checkout examples from the project root. The capture and recording commands use POSIX file locks.

## Start with your own data

Run `tokenmaxx` after installation. It uses `$CODEX_HOME/sessions` or `~/.codex/sessions` and opens the report in your default browser. Use `tokenmaxx --no-open` on a remote machine. Run it again to refresh. When no sessions are available, the example opens separately and preserves your prior personal report.

### Compressed sessions

Tokenmaxx streams `.jsonl` and `.jsonl.zst` sessions without extracting a second copy to disk. Python 3.14 with Zstandard support can read both formats directly. On Python 3.12 or 3.13, install the optional backport from this checkout in a virtual environment.

```sh
python3 -m pip install '.[zstd]'
```

The importer skips symlinks. If a directory contains both `session.jsonl` and `session.jsonl.zst`, choose an import directory containing only one of the pair. Conflicting filenames, damaged archives or missing Zstandard support stop the refresh and preserve your existing report.

## Usage exports

Choose one local file. These importers accept the layouts below. Check the format when your client changes. All timestamps need a UTC offset or Z unless the source uses Unix milliseconds. Each import writes a standalone report under `~/.local/share/tokenmaxx/<format>/`. Use `--out` to choose a different parent or `--no-open` to print the path.

- `tokenmaxx claude session.jsonl` reads assistant messages with timestamp, message ID, model and usage. It retains the last snapshot per message ID. Input includes new, cache creation and cache read tokens. This format supplies no price.
- `tokenmaxx cursor usage.csv` expects Date, Model, Input (w/ Cache Write), Input (w/o Cache Write), Cache Read, Output Tokens and optional Cost. The two input columns must represent separate counts. Included costs remain unpriced.
- `tokenmaxx opencode session.json` reads messages[].info with role, id, modelID, time.created in Unix milliseconds, tokens (input, output, optional reasoning, cache.read and cache.write) and optional USD cost. Supply separate reasoning and output counts.
- `tokenmaxx csv usage.csv` reads the example format below. Input includes cached tokens. Omit cost_usd or leave it empty when unknown.

```csv
timestamp,model,input,cached,output,cost_usd
2026-12-17T14:30:00Z,Example,1200,300,80,0.004
```

Export rows get local row labels. Session counts in this view count rows. Model labels, time, counts and supplied prices can still identify a run. Keep the report private.

Export reports open on the full imported date range. Use Latest day, Last 7 days or Month to date to narrow the view, and Full range to restore all imported rows and their supplied costs.

## Compare your own models

Use `tokenmaxx cup` for a fictional example and a CSV starter. It creates the template once and leaves your edits alone. Copy it to a private directory and replace all example rows. Use unique task IDs and positive integer milliseconds. A pass is 1 and a failure is 0. Choose the same acceptance test and timeout for both routes. Record full elapsed time and spend for failures too.

```csv
task,baseline_usd,candidate_usd,baseline_pass,candidate_pass,baseline_ms,candidate_ms
1,0.05,0.03,1,1,4100,3500
2,0.07,0.05,1,0,5600,4900
```

Run `tokenmaxx cup pairs.csv --baseline Direct --candidate Reviewed`. The HTML omits task IDs. Savings equal one minus candidate cost divided by baseline cost, using all rows. The p90 is the observed time at the rounded-up 90% rank for each route. A lost pass means only the baseline passed. A gain means only the candidate passed. The comparison describes your sample and makes no statistical award. The sealed study workflow below has separate evidence requirements.

## Run the offline demo

Use Python 3.12 or newer with a system IANA time zone database. From the project root, run the following command. The source checkout uses only the Python standard library.

```sh
python3 -B -m tokenmaxx demo
```

Open the printed HTML file in a browser. Select Token Cup, switch between Models and Workflows and select an entry to see its scored cases. The sample compares total cost per correct case for entries that match or beat the baseline accuracy and 90th-percentile time to verdict. All sample entries finish every case. Personal imports without a sealed comparison show which evidence is missing.

## Import personal data

```sh
python3 -B -m tokenmaxx import --sessions "$HOME/.codex/sessions" --zone UTC
```

The default range starts 29 calendar days before today and ends at the import time. Add `--since YYYY-MM-DD` for an inclusive local start date or `--until` with an offset-aware ISO timestamp for an exclusive upper bound. The default zone is UTC. Run `tokenmaxx --zone America/Los_Angeles` for Pacific calendar days. Personal dashboards open on the last 30 days or the full imported range if shorter. Latest day, Last 7 days and Month to date also end at the snapshot cutoff. The Run explorer groups requests by session, model and day. Search by the displayed session ID, model or date. Sort by recency, tokens, requests or public cost. Rows with incomplete prices sort last by cost and show their priced subtotal or an Unpriced label.

The CLI rebuilds the snapshot on demand. It writes `personal/index.html` and `personal/usage.sqlite` under `~/.local/share/tokenmaxx` or the directory supplied with `--out`. Choose a dedicated location outside the project. Keep the sibling `demo` directory for the sample link. Reimport to refresh. An empty refresh preserves a previous personal report.

## What counts

The adapter reads local JSONL files. Each distinct Codex `token_usage_record` response ID counts once at its recorded timestamp. Conflicting duplicates are excluded. The adapter checks input plus output against total. Cached input belongs to input and reasoning belongs to output. Missing breakdowns remain unknown. Cumulative snapshots alone cannot determine request dates, so those files are excluded and identified in Import details. Missing logs mean incomplete coverage. Recorded model names describe the client labels and can include aliases. Comparisons across tokenizers are descriptive.

The overview groups usage by OpenAI Codex, Token Factory and other models. The importer recognizes older Token Factory provider and model pairs for Kimi K3.1 Pro, Flash 1017, Flash 1017 Fast and GLM 5.3 Flash. Unknown labels stay under Other. GLM 5.3 Flash contributes tokens but has no price on the rate card.

Session counts include automated reviews, probes and tests present in the selected directory.

## How the Savings view works

Each request gets a price before aggregation. The December 17, 2026 rate card in `tokenmaxx/pricing.py` uses [OpenAI standard pricing](https://developers.openai.com/api/docs/pricing/) and the [Token Factory model catalog](https://tokenfactory.nebius.com/model-catalog.md). OpenAI requests above 272,000 input tokens use the [long-context rates](https://developers.openai.com/api/docs/pricing?context-length=long) for the whole request. Cache hits count once, reasoning is part of output and Token Factory cache writes count as uncached input. OpenAI writes with unknown duration remain unpriced. The pricing date applies to the full period. Fees, subscription entitlements and credits are outside the calculation.

The Astra and Sol controls reprice Token Factory calls at the selected alternative's public rates. The comparison preserves the recorded quantities and cache behavior. It cannot establish how many calls a different workflow would have needed. Legacy Turbo (`dsv41-turbo`) used dedicated Flash 1017. Its model row uses Token Factory base pricing and counts once toward the Token Factory total and its dedicated subset. The same rate serves as a proxy for dedicated 1214. With identical token rates, changing hosting alone has zero price effect. The cache discount compares the priced mix with zero cache hits. Adding that discount to the model difference would compare incompatible baselines.

Use `--observer FILE` for optional aggregate endpoint usage. The JSON object must have a `cutoff` equal to the report's ISO end timestamp and a `days` object keyed by Pacific calendar date. Each value is an array of eight integers in this order: observed requests, priced requests, input, cached input, output, long input, long cached input and long output. Token counts cover priced requests only. The final three counts are subsets for requests over 272,000 input tokens. Shared figures appear only for fully represented date ranges. They overlap personal usage.

## Connect requests to tasks

Pass `--batches DIR` to join local fan-out check records by worker session. A check supplies a batch and review status. It cannot identify a parent task. For explicit attribution, feed one JSON event at a time on standard input to `python3 -B -m tokenmaxx.capture FILE` on macOS or Linux. Use a dedicated ledger outside the project. The command validates the event, hashes identifiers and prints the task key. It does not dispatch agents or change launchers.

1. Before splitting work, send a `start` event with `parent` (session ID), `turn` (turn ID), `harness`, `workflow` (version), `class` and `origin` (real, test, benchmark or unknown). Carry the returned task key across hosts and batches.
2. For each finished attempt, send an `attempt` event with the same `task` key, `batch`, `session`, `host`, `role`, `route`, `model`, `state`, `start` and `end`. Use distinct sessions for dedicated workers and specify `turn` for shared sessions. Record retries separately. Use `pending` with a null end for an unfinished attempt. The importer counts a request only once and rejects conflicting ownership.
3. After independent review, send a `verdict` event with `task`, `result` (correct, incorrect or unresolved) and `verification` (an opaque evidence reference). Times are offset-aware ISO timestamps. Start and verdict default to the current time.
4. Supply `--ledger FILE` on import. Task evidence groups charges by declared ownership and start date. A priced task still depends on complete declarations and log coverage. Keep ambiguous requests unassigned. No automatic task matching or performance award is inferred.

## Measure savings on matched tasks

Add `--cup /path/to/competition` to the personal import command each time you rebuild. Token Cup reads a sealed set of trials independently of the dashboard date filters. The Models view compares dedicated DSV4.1 with direct Astra. Workflows compares a fresh DSV4.1 draft plus a full Astra review with that same direct baseline. Both comparisons include all declared requests. The differences overlap.

In the original exact-answer comparison, Token Cup divides total public usage cost by correct completions. It reports the observed dollar difference separately from qualified savings. A smaller billable token estimate alone cannot win. Every case needs an independent answer key. A timeout consumes the 90-second deadline. A refusal or timeout counts as incomplete and wrong. No critical errors are allowed. Accuracy, completion and p90 must match or beat direct execution. Total and unit costs must both fall. Missing prices, changed recipes, absent revision evidence and zero denominators block qualification.

Version 1 requires 30 distinct cases and two repeats. The paired percentile intervals use 4,000 seeded draws of whole cases with both repeats together. At 95% per metric, the lower bounds for accuracy and completion changes must be nonnegative, the upper bound for p90 change must be nonpositive and the lower bound for unit cost reduction must be positive. These descriptive intervals cannot establish performance outside the sampled task class. Synthetic pilots never qualify. The no-cache estimate changes prices only and cannot predict cold latency.

### Record a private comparison

The offline adapter takes one JSON object on standard input for each registration or result. It does not call a model. Keep the evidence directory outside the checkout. Use only tasks cleared for both routes and keep answer keys out of model inputs. The harness must supply accurate request counts, timings and revision evidence. Hashes detect accidental edits and duplicate attribution. They cannot prove that the operator disclosed every call.

1. Run `python3 -B -m tokenmaxx.contest register DIR` before execution. Supply `host`, `cli` (numeric version), `class` and `cases`, an array of objects containing the original `input` string and independently determined JSON `expected` answer. If verified, supply `revision_evidence`, the lowercase SHA-256 digest of the local serving record for both pinned revisions. The command prints a plan digest and randomized order of case index, repetition index and arms. Indices start at zero.
2. Run each arm sequentially in that order on the same host with fresh read-only sessions, high effort and no tools. Use `gpt-6.3-astra` for `direct`, `dsv41-dedicated` for `solo` and both models in draft then review order for `review`. The reviewer receives the original input and the draft. Time launch through independent verification with a monotonic clock.
3. Feed each result to `python3 -B -m tokenmaxx.contest record DIR`. Supply `plan`, `host`, `cli`, matching revision evidence if available, `effort` set to `high`, `tools` set to `forbidden`, `case`, `rep`, `arm`, original `input`, offset-aware ISO `start`, duration `ms`, included verification time `grade_us`, final JSON `answer` (null for no answer), boolean `critical` and `attempts`. Inputs and answers are hashed locally. Exact JSON comparison ignores key order.
4. Each attempt contains a unique `session`, `model`, cumulative end time `elapsed` in milliseconds, boolean `ok` and `calls`. Include failures, reviews and retries. Each call supplies a distinct response `id` and a six-element `usage` array of input, cached input, output, reasoning, cache writes and total tokens. See [the recording tests](../tests/test_cup.py) for examples.
5. Run `python3 -B -m tokenmaxx.contest seal DIR`. The command checks every slot before writing the result digest. A sealed set rejects further writes. Preserve its report. A new price card, recipe or revision requires a new comparison.

### Choose a route by workflow

To see all three routes together, supply a `group` and a `source` on every case at registration. The groups are `papers` for weekly paper triage, `load` for concurrency and failure analysis, and `audit` for fan-out batch checks. The source is a distinct lowercase SHA-256 digest of the case's source manifest. The report shows group names, counts and measurements. Keep the source mapping outside the report.

Routing shows the cheapest observed cost per correct completion among routes that match or improve on Astra's accuracy, completion, p90 and total spend, with no critical errors. A tie for lowest unit cost or missing cost evidence leaves the pick open. Each pick describes one group. When every group has a pick, the retrospective estimate uses those routes' recorded costs, correct counts and individual trial times to recompute the combined p90 and total cost. The selection uses the same sample it describes. It cannot earn an award or predict savings on future work. The Cup still uses the frozen full set and its uncertainty and revision checks. Open a group to see where one route succeeded and another missed. Select any trial to inspect the individual verdicts and elapsed times.

The local collector can also supply `--cup-diagnostics FILE` for grouped runs. This optional private JSON contains the sealed `results` digest plus an `errors` array. Each entry supplies `case`, `rep`, `arm`, `expected` and `actual` integer arrays for a completed miss. The importer checks both arrays against their original hashes. It emits a short category and keeps the original verdict. An optional `drafts` array maps every review draft's hashed `session` to the digest of its normalized `answer`. Generate these values from the original session records. The report uses them to count corrections and regressions within the review workflow. Neither diagnostic changes the score.

### Test the original picks on unseen tasks

Pass `--holdout DIR` alongside `--cup DIR` to display a sealed follow-up beside the original comparison. The two directories must be distinct. Each holdout task gets two separate executions per round, all-Astra and the original route for that workflow. Retain the same number of tasks per group and reverse the order in the second round. Use the same price card, effort, deadline and answer checks. No review calls or new route selection enter this test.

The collector must exclude duplicate files, paper identifiers, load runs and worker sessions before dispatch. The importer verifies the reference digest, case and source fingerprints, recorded routes, unique request and session IDs, timing, and round coverage. See `tokenmaxx/holdout.py` for the sealed format. The importer never dispatches work.

The headline compares fresh total costs. A second calculation reuses all-Astra results wherever the route was unchanged, matching the original retrospective. The holdout meets its target on the sample only with at least the registered savings and no regression in correctness, completion or p90. Each of 4,000 draws resamples tasks within workflow, retaining the two rounds and both arms. The dashboard reports separate 95% intervals. They quantify variation among sampled tasks and cannot establish equivalence on untested work. Differences in cache mix, task size and endpoint conditions can affect the estimate.

### Test the routing rule on a broader mix of work

Add `--daily DIR` to an import with both `--cup` and `--holdout`. Daily 100 reads a sealed local run. It checks 100 new task fingerprints, distinct source records, the fixed routes, the preassigned rounds and all 400 timed results. Keep the source index, prompts, model replies and answer keys outside the report.

This comparison weights five workflows by frequency in tagged session summaries. When a session matches more than one workflow, divide its weight equally. Unmatched sessions receive no weight. Use separate archived tasks with exact answers for document outlines, Python interfaces, research triage, VM dispatches and endpoint traces. These checks cannot assess whole projects, open-ended writing or work outside the sample.

Use Astra for the baseline. The fixed policy sends only endpoint analysis to DSV4.1. Before dispatch, assign one Astra round per task to the baseline and use the opposite round for the policy. Both models run twice per task. The primary test has 100 matched pairs. The model comparison uses both rounds for description only. Holding the unchanged Astra results constant isolates the cost difference on switched cases.

The daily protocol in `tokenmaxx/daily.py` uses 10,000 paired resamples within workflows for 95% intervals on percent savings and the change in p90. Savings require an interval above zero and a one-sided paired sign-flip p-value below 0.05 on the mean cost difference. The 29% reference comes from the original sample. For accuracy and completion, one-sided exact McNemar tests require evidence of improvement at a zero margin. Ties leave the no-loss claim unresolved. The joint decision also requires no critical errors and a p90 interval whose upper end is at most zero. Correlated tasks, shared cache conditions and repeated templates can make intervals too narrow.

### Measure verification and conditional fallback

Add `--verified DIR` to the Daily 100 import to compare Astra alone with DSV4.1 followed by a local deterministic check. The sealed directory contains a plan, one receipt for each arm of 100 fresh tasks and a results seal. The workflow counts match Daily 100. Worker audits replace VM dispatch checks. Each task runs both arms, with 50 tasks starting on each arm.

The verifier recomputes the requested fields from the prompt without reading the answer key. On rejection, one fresh Astra session gets the original task. The final answer is graded against a separate key. The verified route pays for both attempts and shares a 90-second deadline across launch, verification, any fallback and grading. A timeout fails even if a correct answer arrives later.

The 95% paired bootstrap interval for savings must lie above 18%. The zero-loss tests for accuracy, completion and p90 still apply. See `tokenmaxx/verified.py` for the protocol and evidence checks. The verifier can solve these exact tasks by itself. The result says little about tasks where verification catches only some mistakes.

To include a separate local solver replay, pass `--local-baseline FILE` with `--verified`. The local JSON contains `plan` (the verified plan digest) and `trials` in registered order. Each trial has the original input digest in `input`, the digest of the independently computed result in `answer` and elapsed calculation time in positive integer nanoseconds in `ns`. Use prepared inputs and no model calls. The importer verifies alignment and grades each digest against the registered key. The display separates this calculation time from the end-to-end model timings. The replay cannot change the registered award.

## Judgment compares open-ended answers

Add `--language DIR` to an import that includes `--verified`. Judgment opens first in Token Cup. Its 100 new tasks use the same five workflow categories. The importer checks source and trial digests against the four earlier rounds. Keep the task packets, original answers and reviewer notes local.

Each route receives the same task. A local check verifies JSON structure, response length and a quote from the source. If the first DSV4.1 answer fails that check, Astra gets one fresh attempt within the original 90 seconds. Both attempts count toward cost and latency. A correct quote can still support bad advice.

The sealed directory contains a plan, two receipts per task, a results seal and `review.json`. Before unblinding, a reviewer grades randomly ordered final answers against the source and prompt. Each decision binds to a receipt digest. The importer checks the order against the precommitted permutation and displays only aggregate metrics, anonymous comparisons and fixed failure labels.

The Cup applies the Verified cost and speed thresholds and uses blind acceptance for quality. The rate depends on the reviewer. Report the cost of all attempts per accepted answer alongside total spend. Offline review and subsequent repairs are outside the measured cost and time. The sample cannot establish savings on an invoice or on full interactive sessions.

## Selective routing on a new sample

Add `--selective DIR` alongside `--language` to open the Selective round first. It uses the same sealed evidence and blind grading format on a new set of 100 tasks. The router receives a workflow label with each prompt. DSV4.1 handles runbook decisions and latency diagnosis first, with one Astra fallback after a failed format or quote check. Astra handles all other work. The baseline runs Astra independently for every task.

The headline uses two fresh calls per task plus any fallbacks. The lower end of the paired 95% savings interval must exceed 15.1%, the rounded estimate from the earlier latency-only replay. The quality, completion and speed rules still apply. The threshold is a fixed target. It does not test whether two independent study estimates differ significantly.

Two replays hold unchanged Astra answers fixed to show how much variation comes from rerunning the same model. Neither can win the Cup. The results apply to the supplied labels, short source excerpts and reviewer. They exclude classifying a new request, later corrections and interactive tool use.

## Guarded routing tests whether fallback fixes mistakes

Add `--guarded DIR` to an import that includes `--selective`. The Guarded tab opens first. The previous round supplies examples for designing the checks. Only the new 100 matched tasks count toward the award. Both routes get the same source and question. The router uses the known workflow label.

On operating decisions and latency diagnosis, the router checks the DSV4.1 draft for format, source quotation and wording associated with earlier mistakes. A flag triggers one fresh Astra call with the original prompt. Both calls and the local check count toward the 90-second limit. Every model call counts toward estimated cost. The other three workflows go directly to Astra.

The reviewer grades randomized final pairs before inspecting flagged drafts separately. The report distinguishes errors corrected by Astra, good drafts replaced, and misses that passed the checks. Wording checks can flag accurate statements or miss paraphrases. The test measures short answers on real material. It excludes tool use and later rework.

## Semantic review tests every workflow

Add `--semantic DIR` alongside `--guarded` to open the Semantic tab first. DSV4.1 drafts an answer for every task. After the local format and quote checks, a fresh session of the same model checks the draft against the request and source. On rejection or an invalid verdict, Astra answers the original prompt once. The reviewer cannot edit the draft. All three calls share the deadline and count toward token cost.

A separate Astra answer on every task provides the baseline. One AI reviewer grades the final pairs without seeing the route, timing or cost. Flagged drafts get a separate assessment afterward. The dashboard shows how many misses the checks caught, how many Astra fixed, and how often a correct draft went to Astra. The two DSV4.1 sessions may share blind spots. Only the full paired comparison determines the Cup. Replays use the first Astra result for tasks outside each selected workflow.

## Sol reviews DSV4.1 drafts before Astra fallback

Add `--cross DIR` alongside `--semantic` to open the Sol tab first. GPT-6.2 Sol checks each valid draft using the same review instructions. A failed check sends the original prompt to GPT-6.3 Astra. The comparison counts every draft, review and fallback against a fresh Astra answer on the same task. Each route appears first in half the blind grading pairs.

The Sol and Semantic tabs cover different tasks. Comparing their savings or catch rates cannot isolate the effect of switching reviewers.

## Privacy and testing

The adapter processes logs locally. Even a report containing only model labels, numeric measurements, opaque keys and timestamps can disclose usage patterns. Keep reports, ledgers and databases private. Neither the demo nor the personal dashboard needs a server or internet access. Use synthetic data for public screenshots, tests and bug reports.

```sh
python3 -B -m unittest discover -s tests
```

The Codex adapter returns rows in the order defined by the SQLite events schema in `tokenmaxx/__main__.py`, plus coverage counts. Schema version 2 adds request and turn keys, per-request prices in integer nanodollars, and task, attempt and allocation tables. Adapters must validate untrusted labels before rendering, use stable opaque session keys and document their counting boundaries. Test new adapters with synthetic duplicates, incomplete fields and content exclusion checks.
