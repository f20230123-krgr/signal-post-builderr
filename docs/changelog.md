# Changelog

How the agent changed between submissions, moved unedited from the README. Numbers in each
entry belong to that revision; the README has the latest run.

All pipeline stages (resolve/universe/crawl/extract/verify/registry_extras/
assemble/envelope), both storage components (cache, snapshots), the
orchestrator (budget governor + async runner), and the self-check scoring
harness are implemented and covered by unit + integration tests (built
test-first: every module has a red-then-green history in the tests it ships
with).

This was built in two passes. The first implemented every stage against this
repo's own `docs/` interpretation of the public problem statement. The second
followed up by fetching and reading every document actually linked from
builderr.ai/challenges/signalpost (the real source policy, agent playbook,
learning harness, evaluation contract, the runnable reference agent's code,
and the 411,160-company universe file -- both published SHA-256 hashes
verified against the downloaded bytes) and reconciled several real gaps found
there:

- **Output format**: the reference agent's `OUTPUT_CONTRACT.md` defines a flat
  `claims`+`evidence` envelope, not this repo's nested `CompanyProfile` --
  `src/pipeline/envelope.py` is the export layer that converts one to the
  other, since that's almost certainly what an automated evaluator parses.
- **Free, reproducible identity**: the frozen universe file lets `resolve()`
  skip the live registry call entirely for any covered org number --
  zero request-budget cost, byte-identical for every entrant.
- **Evidence completeness**: `Claim` gained `content_hash`, `source_class`,
  `extraction_method`, and `match_confidence`, per the real source policy's
  "every claim records ... content hash and extraction method."
- **More official-registry coverage**: `src/pipeline/registry_extras.py`
  pulls leadership roles, filed annual accounts, and registered workplaces
  from Brreg's own `roller`/`regnskapsregisteret`/`underenheter` endpoints --
  same trust tier as `resolve.py`, no source-policy ambiguity.
- **Same-domain company pages**: `crawl()` can now also fetch `/about`,
  `/careers`, `/contact`, `/news`, `/investor`, etc. on the entity's own
  domain (opt-in via `company_owned_paths`) -- explicitly prioritised by both
  the agent playbook and the learning harness.
- **Honest HTTP status handling**: a 404/403/5xx response is no longer
  silently treated as a successful fetch.
- **Pinned dependencies**, per the "reproducible setup" official-run check.
- Deliberately **not** pursued: `signalpost-sources.md`'s own restrictions
  rule out scraping LinkedIn/proff.no/purehelp.no directly (checked their
  actual `robots.txt`/access behavior -- purehelp.no explicitly disallows the
  exact pages needed, proff.no returns 403 even on `robots.txt`).

A third pass (September 2026) focused on coverage and precision:

- **Hiring signals from NAV's official job-vacancy feed** (a public feed for
  outside developers, with a published access token). An ad is attributed only
  when its employer org number is the company's own or one of its registered
  sub-units; only the job title and dates are published, never contact details.
- **Free registry identity facts**: industry, legal form, employee count and
  operating status from the universe manifest (zero requests), plus founding
  date and former names from the live registry record.
- **Dated activity for every company**, including the majority with no
  website: registry change events, founding and renaming dates, JSON-LD events
  and declared RSS/Atom feeds.
- **Workplaces for every company** (its own registered location when it has no
  sub-units) and **company-owned social profiles** read from site markup.
- **Precision filters on website search**: aggregator and directory pages,
  directory-shaped URLs, foreign lookalike domains, shared venues, pages that
  publish a different company's org number, and short near-miss names are all
  rejected. A page that publishes the company's own org number is accepted
  even under an unrelated brand name.
- **A fourth search round** using the company's most recent former name, only
  when no other registered company holds that name.
- **Graceful key failure**: a dead or exhausted search key is detected at
  startup and mid-run, switched off for the rest of the run, and reported;
  search results are cached per day and search spend is recorded.

**Synthesis (earlier passes).** The first submission carried no synthesis in its envelopes;
the second added templated answers with sources; since October each envelope carries one
short dated `summary` instead (below and in "The summary" above), and the `answers` list
is gone.

**Social links (September).** Profile links are read from anchors, `data-href` attributes,
embed widgets and JSON-LD `sameAs`, all through the same profile rules
(`src/pipeline/social.py`).

A fourth pass (October 2026) followed Builderr's per-family coverage feedback on the
third submission (websites 4.5%, hiring 0.0%, social 72.7%, dated news 46.8%; "turn the
facts into a shorter dated summary instead of a list"). Every external family starts from
the company's own site, and the scored run cannot be assumed to have search keys, so the
work is keyless first:

- **Hiring signals (was 0%).** The crawler reads the careers link a company's own pages
  already contain (never a guessed path; same site, its subdomains or a known
  applicant-tracking platform). It publishes "Careers page lists N open roles, e.g. ..."
  when the page's HTML lists job-detail links, otherwise "Careers page: <url>", which says
  the page exists and nothing about openings. No-openings pages, error pages, footer links
  and general job boards publish nothing. On 100 real companies with sites, 0 -> 10 with a
  hiring claim.
- **Website evidence.** A registered website used to be cited to the registry snapshot with
  the URL repeated as its span. It is now sourced from the company's own page (hash,
  retrieval time, the org-number line or the page's own name for the company), at the
  address the site resolves to.
- **Keyless website discovery.** For companies with no registered website: NAV's employer
  homepage, the registered e-mail's own domain, and a few name-derived domains that resolve
  in DNS. Every candidate passes the same identity gate as a search hit, which now also
  accepts a page showing the registered phone or street address; a name-derived guess
  additionally needs proof (org number, phone, address, or registered postcode and town with
  the name). 100 random companies with no registered website: 9 sites found, all correct.
  A guess that spells the company's whole name may also stand on the whole name plus the
  registered town or municipality on the page, when no other registered company has the
  same name (sixth revision, Nov 5; 20 sites in 1,300 companies, all correct on review). Never a
  for-sale or parking page, never a redirect to another name's site (a developer's project
  page), and no guessed site without its own org number when another registered company has
  the same name (a listed parent and its subsidiary sharing an address).
- **Dated news.** Norwegian and English date formats and `<time datetime>`, each date paired
  with its headline ("Headline (YYYY-MM-DD)", the headline as the span), plus the site's own
  news link. Companies with a site-sourced news claim: 8 -> 23 of 100.
- **Financial figures.** Revenue, operating result, result before tax, annual result, assets,
  equity and debt per filed year (newest two), each with its period, period end date and the
  filing's own text; a link to the filed accounts for years the registry lists. A figure the
  filing does not state is omitted, never zero.
- **Social profiles.** Only a company's own profile: no staff members' personal LinkedIn pages,
  Instagram posts, share links or videos; tracking parameters stripped; one claim per profile.
- **Roles and workplaces.** Roles carry the registry's last-changed date and the holder's name
  as written; workplaces carry their full registered address.
- **Websites from the live registry record.** The live Brønnøysund record's `hjemmeside`
  is read for every company (the universe file lists a website for far fewer). Against
  Builderr's own 100-company reference sample, the keyless run matches 77 of the 97
  registered domains, with 6 more being the same company under another domain.
- **Crawling the site's own links.** Contact and about pages, careers and news are reached
  through links the site itself publishes (and its sitemap, careers and news first), never
  by guessing paths; WordPress sites' own post list gives dated news; social profiles a
  site ships as script data are accepted only when the account name resembles the company.
  Requests carry an identifiable crawler name with a link to this repository.

After the official feedback of 2026-10-06 (websites 4.0%, hiring 0.0%; "explain the
financial trend instead of listing values; show the period behind ... claims"):

- **The financial trend in words.** The summary says how revenue moved on the previous
  filing, whether the company made a profit or a loss and its share of revenue, whether that
  is a turnaround or a swing into loss, and which way equity moved. Every figure and
  percentage is computed only from the two cited filings, and a test checks each one.
- **Dates on every figure.** The head count carries the date the registry recorded it, news
  items their publication date, accounts their period and period end; an upcoming event is
  never called the latest news.
- **One record per fact.** One claim per social profile however the site spells the link,
  one per careers page across language copies; a single job ad is published as the role
  (title and posting date) and never labelled a careers page; HTML entities in job titles
  read as plain text while the span keeps the page's own text.

Final pass for the fourth revision (2026-10-07):

- **Every registry role.** Deputy board members, auditor, accountant, partners and business
  manager are published as well as management and the board, as Builderr's own reference data
  does (a median of six roles per company); an organisation holding a role carries its
  organisation number. The summary's "Led by" names only people who run the company.
- **Spans a checker can find.** Every registry claim quotes the exact text of the response it
  cites (an address object, a filing's figure, an update's date and type, a JSON key and
  value), checked by a test against the served text. Identity claims cite the live registry
  record, an address a reader can open, whenever it was read.
- **What the company does.** The registry's own description of the company's activity (or its
  statutory purpose) is published and quoted in the summary; the industry reads in English
  using Statistics Norway's official labels (shipped as `src/data/industry_en.json`).
- **Only the company's own social profiles.** A named account must resemble the company's
  name or domain, so a parent group's account, an owner's personal brand or a supplier's
  channel is not published as the company's; Facebook feed posts are not profiles. Tested
  against the 76 profiles Builderr's own crawl confirmed: none removed.

On the self-check harness's fixture sample (10 companies: 4 hand-verified
with websites, plus 6 with no website on file to represent the ~89% majority
case), all three of our self-check targets are met: coverage 34.56/35, weighted
company recall 100%, external precision 100%.

Use `/self-score` to re-run the harness and quote fresh numbers, and
`/guard-check` before any PR to confirm no standard has regressed.

Sixth revision (2026-11), after Builderr's November feedback on 300 companies (38 of 46 websites
right; the rest a parent's or a builder's) and its audit of 40 never-seen companies (23 October: "7 social
accounts, 11 news items and 4 websites were someone else's"; "many 'news' items were not news";
"careers landing pages were published as jobs"). Measured on 300 never-seen companies (100 random,
100 with a website, 100 held back until the end) plus Builderr's sample, every removed item
hand-checked against v5:

- **News is a dated post with its own page.** An item counts only when it links to its own post
  on the company's site (or the company's press-release service: Oslo Børs NewsWeb, Cision,
  GlobeNewswire, Mynewsdesk, NTB, Euroland). Not a shop's product or "new arrivals" feed, not a
  contact, cookie, careers, project or listing page, not a one-word label ("Historie"), not a
  website builder's "Hello world!" post, and not "Article" mark-up on a page that is not a post.
- **Hiring is a single job ad.** "Careers page: <url>" is no longer published; open roles with
  their own link, single ad pages and posted job ads are. A role on a larger organisation's
  careers site is not this company's.
- **Ownership.** A phone number or street address proves a site we found ourselves only with the
  company's name in the domain or on the page (a parent's switchboard number had put hagland.com
  under SLETTESTRANDVEIEN 4 AS); the org number alone still does. A social account named with a
  foreign company form ("epsco-ltd"), a group's account for a member company ("autoin-gruppen")
  or a branch's account ("uniteperformancelarvik") is not the company's own. A registered website
  that another registered entity lists as its own, and whose domain is that entity's name
  (VERKSTEDVEIEN 3 AS registers entra.no: ENTRA ASA's), is reported as ambiguous.
- **A website must show the company's own name or number** (official feedback, Nov: the wrong
  websites "were mostly a parent or a builder"). A registered or found site counts as the
  company's when a page states its organisation number, or the home or contact page names it as
  the site's own (a builder's project page naming the company does not). A site that names
  another organisation's number instead, or neither, is left blank as "can't tell" with the
  reason, and nothing from it is used; a domain that spells the name stands when the site states
  no other number. Social pages come only from a proven site's home or contact page.
- **Confidence and "can't tell".** Every profile carries `summary.confidence` (high: registry
  only, or the site states the org number; medium: the site names the company; low: we could
  not tell which website is the company's) and `summary.cant_tell`; a blank claim carries its
  one-line `reason`. The viewer shows the mark on every company, a "Can't tell" filter, and the
  reason on the field.
- **What we looked for and did not find is in the claims.** A social profile, a job ad or a head
  count we searched for and did not find is a `not_available` claim with its reason ("the
  company's website links no social profile of its own"; "no website is registered with
  Brønnøysund or was found under the company's name, so there is no careers page to read"),
  not just absent; the summary's percentages say they are calculated.
- **Social links in Builderr's own form.** A profile is published as Builderr's reference data
  writes it (`https://facebook.com/afgruppen`: no `www.`, no trailing slash, `x.com`); the
  evidence quotes the link as the page writes it. A footer account named after the company is
  kept when the page calls itself by another name ("HMHcement.no", "Mestra Entrepenør AS"), and
  a profile listed by the site owner's nested publisher/founder mark-up is read.
  Letters such as æ, ø and å are written as the browser sends them (`velv%C3%A6re`), as
  Builderr's data does, and a front page served at `/home`, `/hjem`, `/forside` or
  `/index.html` counts as the home page its profiles are read from (Nov 5).
- **No news from the future.** A site item dated more than a day after it was read is an
  upcoming event or a deadline ("Barneminimesse Stavanger (2027-02-09)"), not a post, and is
  left out (Nov 5). Nor are posts injected into a hacked site ("kypit kyrsovyu_aton", spam
  words) or a "headline" that is only the company's own name.
- **After the 13 November feedback** (80 claims checked, 70 right; two wrong examples were social
  pages of related companies). A social account known only by an id (a YouTube channel id, a
  numeric LinkedIn or Facebook page id) is left out, because it cannot be tied to the company's
  name. An account that is not simply the company's name or domain is checked against the
  register, and left out when it spells another registered company's name ("rogeraamodteiendom"
  is ROGER AAMODT EIENDOM AS, not ROGER AAMODT BYGG AS). Each news item now carries its own post's
  address ("Headline (YYYY-MM-DD) - https://..."), as open roles do, and a theme's demo post or a
  product listed as a post is not news.
- **Parent and sister companies' websites (same feedback).** A subsidiary or a local branch often
  registers, or is found under, its group's site (heimstaden.com for HEIMSTADEN PROPERTY 4 AS,
  diabetes.no for DIABETESFORBUNDET KONGSBERG, backe.no for BACKE TRONDHEIM AS). When a site never
  shows the company's whole name or org number, its domain does not spell the whole name, and
  Brønnøysund has another company under exactly the shorter name the site uses (or listing the
  same website), the site is that company's: the website is left blank with the reason, and no
  social page, news item, job or description is read from it. A registered site that never shows
  the company's name or number keeps its registered address, but nothing read from it is published
  unless its domain spells the whole name or its initials.
- **Only linked, real posts are news; only real ads are jobs.** A news item must link to its own
  post on the company's site (a post marked up on its own page links to that page). Left out: an
  author's name or a duplicate with no link, items that share one link (a form's thank-you page),
  service pages, a theme's demo posts and lorem ipsum, car ads, protected pages and section
  headings. An "åpen søknad" form is not an open posting, and an ad listed with its title is not
  listed again as a bare link. A page title used as the site's name is cut to the part that names
  the company ("Isoenergi Vestland AS", not "Blåseisolering i Bergen og omegn | ..."), and a site
  builder's template text or code is not taken as the company's description.
- **Audit of 80 random claims (14 November).** Drawn from the 1,000-company run's website, social,
  news, job, brand and description claims and checked against their sources: 78 right. The two
  wrong ones were a website theme's 2016 demo posts on the site of a company founded in 2024, so a
  site item dated before the company was founded is no longer published. A "headline" that is only
  a company's name ("Sparebank1 Østlandet AS", a project reference) is not news, and a menu or
  keyword list ("Smidig Support Smidig Drift Smidig Backup ...") is not a description.
- **A summary with its sources visible (synthesis).** The brief scores synthesis on explaining
  "what the company does, what changed and what remains unknown, with sources for its
  conclusions". `summary.text` is now written in labelled parts (What it does, Money, People and
  presence, What changed, Key signals, What remains unknown), each sentence followed by the
  numbers of the sources it rests on ("[1][3]"); `summary.sources` names each numbered source in
  plain words with its address and retrieval date ("Register of Company Accounts: FY2025
  accounts"); `summary.markdown` is the same summary ready to read with the numbered sources at
  the end; `summary.signals` lists up to six cited flags a reader acts on (revenue up or down a
  quarter or more, a loss, negative equity, a registry status other than active, a new managing
  director or board in the last year, a recent renaming, a young company, hiring now); and
  `summary.unknown_detail` gives each gap with its reason. The sentence list (`sentences`, each
  now with its `part` and `sources`) and `plain_text` are unchanged. A revenue change above 300%
  is stated as the two amounts, not as a percentage. A company's description and brand come
  only from its own pages, never from a job board it links to (KITRON ASA's careers link led to
  teamtailor.com, whose own description had been published as Kitron's).
- **Viewer links.** Social profiles show as "Facebook · name" buttons in the company header,
  the org number opens the Brønnøysund record, news headlines and open roles link to where they
  were found, the summary's website, profiles, role and headline are links, compare links the
  website, profiles, job and news, and the evidence panel can open the page at the quoted text
  or copy the quote.
- **Registry "slow down".** A 429 (or 503 with Retry-After) from Brønnøysund starts one shared
  pause (what it asks for, at most 5 s) and the request is retried up to twice, instead of that
  company's registry data being lost.
- **Same registry data, same budget.** Every registry figure and role is unchanged; on Builderr's
  sample site news went 267 -> 219 items and hiring 38 -> 34 claims, all removals junk or another
  company's; 0 material changes on refresh; viewer tasks pass on laptop and phone.

Fifth revision (2026-10-14), after Builderr's C300 estimate (74.59: recall 32.19, precision
30.00, synthesis 8.40, UX 4.00; "5 of 43 verified hiring-bearing companies matched ... capture
role title, direct URL, and company match"; a USBL article attributed to STRANDVEGEN BOLIGPARK AS):

- **Only the company's own site lends content.** When a company registers a website that neither
  names it nor carries its name (or, outside housing co-ops, its initials: nkl.no for Norske
  Kokkers Landsforening) in the domain (an owner's, a housing manager's or a chain's site),
  the registered website is still reported, cited to the registry, but nothing read from its pages
  is attributed to the company. On Builderr's 100-company sample this removed content for 3
  companies, all of that kind.
- **Role-level hiring.** Each open role a company's careers page lists is its own claim, "Open
  role: <title> - <direct link>", sourced to that careers page (the company match): titles from
  the heading inside a card or above a "Les mer" link, and individual ads on FINN, NAV's
  arbeidsplassen and Jobbnorge when the company's own page lists them. Staff profiles,
  ad-section headings and open applications are never roles. Measured on 120 companies:
  role-level hiring for 3 -> 7 companies, 30 roles, each hand-checked. A longer NAV feed window
  (120 days) was measured and not built: 0 more matched companies in 1,000.
- **What the company does, in its own words.** The homepage description is quoted in the
  summary (as Builderr's own sample shows it), with the registered activity as the fallback.
- **Viewer.** A website-identity panel per company (how the site was proven to be the company's,
  with the quoted text and page hash), a one-line run audit above the list, labelled coverage,
  and touch-sized compare checkboxes.
- **What changed, even on a first run.** The summary states the latest dated changes the profile
  already holds (management or board change, a recent renaming, the newest registry update), each
  cited; the viewer shows Builderr's five data areas ("n/5 data", an "All five areas" filter,
  "Most data found" first), as Builderr's own sample site does.
