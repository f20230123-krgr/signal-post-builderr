# Signalpost Agent

Give it a Norwegian organisation number. It returns a company profile where every fact links
to its source: who runs the company, its filed accounts, workplaces, website, social
profiles, news and open jobs.

Built for the [Builderr "Signalpost" challenge](https://builderr.ai/challenges/signalpost).
It uses fixed rules and fuzzy name matching, with **no AI model, no API keys and no paid
services**.

**[Open the live viewer](https://f20230123-krgr.github.io/signal-post-builderr/)**

![The viewer: a searchable company list beside a summary of how much was found](docs/images/viewer.png)

## Results

From the [1,000-company run](https://f20230123-krgr.github.io/signal-post-builderr/corpus/) of 14 November 2026:

| Measure | Result |
|---|---|
| Companies completed | 1,000 of 1,000 |
| Published claims | 33,569, each with its source and retrieval time |
| Web requests | 10,890, or about 11 per company |
| Time | 40 minutes |
| Cost | $0 |

How many of the 1,000 companies had each kind of data:

| Leadership | Accounts | Website | Social profile | Open jobs |
|---|---|---|---|---|
| 991 | 997 | 138 | 53 | 5 |

Registry data is nearly complete. Website, social and hiring data is sparse: most of these
companies had no website the agent could confirm, and it leaves a field blank with a reason
rather than guess. In a hand check of 80 random website, social, news, job and description
claims from a 1,000-company run, 78 were right.

## Quick start

Needs Python 3 (last tested on 3.13).

```bash
pip install -r requirements.txt
python -m pytest tests/        # 714 tests, no network needed

echo 923609016 > batch.jsonl   # one organisation number per line
python -m src.run_batch --input batch.jsonl --out out/
```

Then open `out/index.html` in a browser. The first run also downloads Builderr's public
company list and checks it against a published SHA-256 hash.

## How it works

```
org number -> resolve -> crawl -> extract -> verify -> assemble -> profile + snapshot
```

| Stage | What it does |
|---|---|
| Resolve | Finds the legal name in Norway's official company registry |
| Crawl | Reads the company's own website, following the links it publishes |
| Extract | Pulls facts from structured page data first, then from plain text |
| Verify | Drops facts that can't be tied to this company |
| Assemble | Builds a validated profile, marking each field as found or not, and why |

## Design choices

- **Avoiding the wrong company.** Many companies have similar names. A website is accepted only
  if it shows the company's organisation number or passes name and ownership checks. Fuzzy name
  matching (RapidFuzz) needs a score of 90 out of 100.
- **Ten companies at a time.** Most of the time is spent waiting on websites, so each company
  runs in its own thread, and asyncio limits how many run at once.
- **A hard request limit.** Each group of 100 companies may send at most 2,000 requests,
  counting redirects and retries. Near the limit, the agent skips optional work and still
  returns a result for every company.
- **History is kept.** Every run adds a new snapshot and lists what changed since the last one.
- **Safe fetching.** Links found on web pages are checked first, so they can't send the agent to
  private or internal addresses.

## Known limits

- Hiring data is the weakest area: 5 of 1,000 companies.
- A profile covers only what the registry and the company's own site publish.
- Job ads from Norway's public job feed are matched on the employer's exact name, so ads posted
  under a brand name are missed.

The full list is in [LIMITATIONS.md](LIMITATIONS.md).

## Where things are

| Path | Contents |
|---|---|
| `src/pipeline/` | The stages above |
| `src/orchestrator/` | Parallel running and the request limit |
| `src/storage/` | SQLite page cache and snapshot history |
| `tests/`, `fixtures/` | Tests and the sample data they use |
| `results/` | An earlier 1,000-company run (4 October 2026), kept as history |
| [docs/architecture.md](docs/architecture.md) | Design reasoning |
| [docs/running.md](docs/running.md) | Output format, options, optional search keys and safety rules |
| [docs/changelog.md](docs/changelog.md) | What changed in each revision |

Built with help from Claude Code; `CLAUDE.md` holds the instructions it worked from.
