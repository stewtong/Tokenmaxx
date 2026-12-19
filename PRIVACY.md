# Keep usage evidence local

Tokenmaxx reads a directory you select and writes a local HTML report and SQLite database. The viewer runs offline. The public runner prints prompts or grades supplied answers. Neither sends data to a model. Using a separate collector or inference service creates a separate disclosure decision.

The default command looks in the local Codex sessions directory. It opens the report with your system browser unless you pass `--no-open`. Downloads during installation use the network. Export commands only read the file you select. Paired CSV reports keep the route names and numerical totals and omit task IDs. Model labels, costs and timing in all local reports can be identifying.

The `fanout` command reads only the selected usage exports and optional grades CSV. It writes a separate HTML file under `fanout/index.html` in the output directory. It keeps batch IDs, job numbers, model and route labels, timings, status codes, counts and grade totals. It does not open worker answers, job inputs or Codex histories. Keep grades outside your repositories.

## What can identify a run?

Even without a prompt, a timestamp, model, usage amount, source fingerprint or session digest can link two records. An HTML report embeds its data. Treat screenshots, databases, exports, prompts, completion text, review notes, keys, local instructions and every file in a trial directory as private. Logs may contain credentials. Never submit them in issues, pull requests or CI artifacts.

Keep inputs and output folders outside this checkout. Ignore rules reduce accidents but do not remove files already tracked. Use the synthetic fixtures when reporting a bug. If a credential was shared, revoke or rotate it at its provider and alert the maintainer privately without repeating the value.

The public benchmark needs no provider connection. Only an adapter you supply can send requests to providers. Keep registered plans, local traces, journals, reviewer packets, private mapping files and human grades outside the checkout. The public replay includes only the reviewed simulation summary.

## What ships?

The public summary contains numerical study and workflow totals, uncertainty estimates and diagnostic counts. The four approved JSON files contain Issues 500 aggregates, the earlier study totals, fictional examples and the simulated scorecard. The Issues 500 export excludes issue IDs, excerpts, answers, per-task measurements and model traces. The source archive excludes all local evidence. Its builder uses an explicit file list, verifies all four data files by digest, rejects links and checks for common disclosure patterns. A scan cannot detect every sensitive string. Inspect all new text and data before distribution.

To prepare a clean source tree, run `python3 -B tools/release.py --zip /path/outside/checkout/tokenmaxx.zip` with a new destination. Inspect the archive before sharing. The builder preserves the local working directory. Publish only from a clean export.

## What does GitHub Pages receive?

The live demo combines seeded usage records with the reviewed numerical study summary. It includes the synthetic pilot. It has no importer, upload form, analytics or model calls. GitHub serves the page and receives the usual web request. The dashboard stores the theme choice in your browser.

The manual Publish demo workflow builds on the main branch. It checks the source list and data digests, runs the tests and uploads only a new directory containing one HTML file. To inspect the same page locally, run `python3 -B -m tools.pages ../tokenmaxx-site` from a clean checkout. Choose a new output directory outside the checkout. Never deploy a personal report or a checkout as the site.
