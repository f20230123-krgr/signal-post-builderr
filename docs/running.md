# Running the agent: output, cost, keys and safety

Reference detail moved from the README.

## Input and output

`batch.jsonl` is one Norwegian organization number per line, e.g.:

```
923609016
997770234
```

`run_batch` writes into `--out`:
- `envelopes.jsonl` -- one submission envelope per input, matching the
  reference agent's `OUTPUT_CONTRACT.md` shape (`claims`/`evidence`/`run`/
  `changes`/`errors`/`operations`) plus a `summary` -- this is the file to submit
- `index.html` (also written as `report.html`) -- **Signalpost Atlas**, a self-contained viewer of those same
  envelopes (open it in any browser, no server): search and filter the
  companies, compare up to four side by side, and press *Evidence* on any fact
  to see its source link, retrieval time, reporting period, content hash and
  the exact quoted text. Works on desktop and phone, light and dark.
- `manifest.txt` -- the exact organisation-number manifest processed
- `run-report.json` -- machine-readable requests/spend/runtime totals, and which
  optional search keys the run had (`search_keys`)
- `snapshots/` -- append-only `CompanyProfile` history (idempotent refresh)

## Reviewing the output (find, compare, verify)

After a run, open **`<out>/index.html`** in any browser, desktop or phone. It is one file with the
data embedded: no server, no network, no install.

1. **Find:** type a company name or organisation number in the search box (or filter: "All five
   areas", Website, Hiring, ...). The list opens on "Most data found".
2. **Compare:** tick two to four companies in the list, then press **Compare** in the bar at the
   bottom: one table, differences highlighted.
3. **Verify:** open a company and press **Evidence** next to any fact, or a numbered citation in the
   summary: the source address, retrieval time, reporting period, content hash and the exact quoted
   text. The "Website identity" card says how the website was proven to be the company's.

The same viewer for the submitted smoke test is hosted at
https://f20230123-krgr.github.io/signal-post-builderr/.

**The summary.** Each envelope's `summary` is one short, dated narrative: what
the company is and what it registered that it does (quoted), how its latest filed
year went (revenue trend, profit or loss and margin, equity, all computed from the
cited filings), who runs it, where it operates, its web presence, hiring and latest
dated news, what changed since the previous run, and what could not be found, plus a
one-line `headline`. Every sentence lists the
claim fields it rests on and the ids of the evidence records that support it;
a gap is named under `unknowns`, never guessed or turned into zero.

```json
{"as_of": "2026-10-07", "headline": "ELOPAK ASA: active, revenue 753.0 m EUR (FY2025, up 7%)",
 "text": "As of 2026-10-07: ELOPAK ASA (org. no. 811413682) is a public limited company (ASA) in manufacture of paper and paperboard ... In FY2025 (year to 2025-12-31), revenue grew 6.6% on FY2024 to 753.0 m EUR and the company made a net profit of 65.5 m EUR (8.7% of revenue), turning round from a loss of 465 k EUR in FY2024 ...",
 "sentences": [{"text": "...", "fields": ["legal_name", "..."], "evidence_ids": ["ev-1", "ev-4"]}],
 "changes": [], "unknowns": ["hiring signals"]}
```

**No keys.** Builderr's official runs use the credential-free public-source path and never
participant-owned keys, so the agent is built and measured for exactly that: the registry,
company-owned sites and free public sources. Without keys it prints one informational line
and carries on; it never prompts or waits for input.

If `signalpost-company-universe-2025.jsonl.gz` is present in the working
directory (or passed via `--universe`), identity resolution for any covered
org number is free and network-free (Builderr's own frozen, hash-verified
manifest) -- see `src/pipeline/universe.py`.

The file is not stored in this repository. If it is missing, the run downloads
it once from `builderr.ai` (one request), keeps it only if its SHA-256 matches
the hash Builderr publishes, and saves it next to where you ran the command. If
the download fails, the run carries on with live registry lookups: identity,
industry, legal form, employee count and operating status then come from the
live Brønnøysund record instead (same fields, same source class).

## Cost and optional keys

**Expected cost per official run: $0.** No model, no paid API and no key is used.
Builderr's official runs use the credential-free public-source path, and this agent is
built and measured for exactly that: the Brønnøysund registry, NAV's public job-vacancy
feed (its access token is published by NAV and fetched at run time) and each company's
own website.

**Measured on 2026-10-06** (default command, no keys, no browser, universe file present;
two sets of 100 companies drawn at random from the universe, never seen by the agent
before; real outbound requests, redirect hops and retries included):

| Run | Companies | Real requests | Wall clock | Errors |
|---|---|---|---|---|
| Random set A, default (10 at a time) | 100 / 100 | 934 | 290 s | 0 |
| Random set B, `--concurrency 20` | 100 / 100 | 907 | 260 s | 0 |
| Builderr's 100-company reference sample (larger sites) | 100 / 100 | 1,563 | 360 s | 0 |

So a 1,500-company official run takes roughly 75 minutes at the default, and every
100-company chunk stays far under its 2,000-request and 45-minute limits. The agent starts
skipping optional extras at 1,800 requests and stops fetching at 1,940, so a heavy chunk
degrades instead of overshooting. Raising `--concurrency` buys little (the slowest sites
set the pace) and adds load on the registry, so the default stays at 10.

**Optional search keys.** If `EXA_API_KEY` or `PARALLEL_API_KEY` is set, it is used after
the keyless candidates to find a website for companies whose registry record has none;
every candidate still has to pass the same identity check. They are never needed, and an
official run does not have them. A dead or exhausted key is detected at startup and
mid-run, switched off for the rest of the run, and reported in `run-report.json` under
`degraded_providers`; `--exa-first-round-only` and `--max-search-spend USD` limit your own
spend when you do use one.

### Requests, secrets, caches and outbound URLs

**Request limit.** Builderr's limit is 2,000 outbound requests per run,
*including redirects and retries*. Every client the agent builds goes through
`src/pipeline/net.py`, which counts each request that is actually sent, redirect
hops and retries included, and the budget governor enforces that real number
(not one per page). The agent starts degrading (skipping optional extras) at 90%
and stops fetching 60 requests short of 2,000, so requests already in flight
when it stops cannot push the run over. `run-report.json` records
`requests_used` (real count, startup requests included) and
`outbound_requests_measured` (an independent count of everything sent).

**Secrets.** The optional keys are read from the environment variables named above
and nowhere else. They are never written to `run-report.json`, envelopes,
snapshots, caches or logs, and no key is stored in this repository.

**Caches.** The only caches are: (1) `cache.sqlite3` in the `--out` directory,
created empty for each output directory and never shipped, holding fetched
public web pages and search-API responses keyed by URL, request and date (never
a key); and (2) the company-universe file described above, a public Builderr
file verified against its published SHA-256. Nothing else is cached or
pre-populated.

**Outbound URL policy.** The agent follows URLs it finds on third-party pages,
so every request is checked before it is sent, redirect hops included: only
`http` and `https` are allowed, and a URL is refused if its host is
`localhost`, an internal-looking name (`.local`, `.internal`, ...), a
private, loopback, link-local (including the cloud metadata address) or
carrier-grade-NAT IP address, or a name that resolves to one. A refused request
is not sent and not counted, and only costs that one fetch. Known limit: the
name is resolved once for the check and again by the HTTP client, so a hostile
DNS server could in principle answer differently the second time.

## Optional headless browser

`--browser` renders pages whose content is drawn by script. It is off by default and needs
`pip install playwright==1.55.0 && python -m playwright install chromium`.

## Self-check

`python -m src.scoring.self_check --fixtures fixtures/` scores the agent against 10 labelled
companies. Unlike the tests it calls the live registry and websites, so it needs network
access; offline it reports 0% recall.

## Submitting

Per Builderr's current submission template: email `submit@builderr.ai` with the agent name,
repository URL, exact commit hash, a 100-company smoke-test result or report URL, the one
command (`python -m src.run_batch --input batch.jsonl --out results/`), models / APIs /
licences (`LIMITATIONS.md`: no model; free public sources; no keys), expected cost per
official run ($0) and a contact for results.

The hosted viewer is built from finished runs with
`python -m src.build_site --corpus results --smoke <smoke-run-dir> --out site` and served
from the `gh-pages` branch: the smoke test at the root (with its raw envelopes, run report
and manifest to download) and the full corpus under `corpus/`.
