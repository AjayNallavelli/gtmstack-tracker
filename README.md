# GTMStack Tracker (v1)

GTMStack Tracker is a static website that lists AI sales and outbound tools (AI SDR agents, cold email, data and enrichment, deliverability and warmup). For each tool it keeps the current price plus a dated history of pricing and plan changes and a "What changed" feed. Competing directories only show today's price.

## Layout

```
data/tools.json           # the dataset: 39 tools, tiers, pricing URLs, affiliate_url (blank)
data/VERIFICATION.md      # per-tool verification status (public / partial / contact_sales)
data/snapshots/YYYY-MM-DD # daily raw text (.txt) + extracted pricing lines/price points (.json)
data/changes.json         # change log produced by the diff (feeds /changes/ and RSS)
scripts/snapshot.py       # fetch -> normalize -> snapshot -> diff  (daily job)
scripts/build.py          # Jinja2 static site generator -> dist/
scripts/seo.py            # derived pricing facts, FAQ text (FAQPage JSON-LD), alternatives + /best/ roundups (data-only)
scripts/check_links.py    # internal link checker + rel=sponsored check for affiliate links
scripts/seed_tools.py     # one-time seed used to create tools.json (do NOT re-run; it overwrites)
templates/, static/       # HTML templates and CSS; static/root/* is copied verbatim to the site root (Search Console file) (no JS framework; ~2 KB inline JS for filters)
newsletter/issue-001.md   # draft of the first newsletter issue (not sent)
site.json                 # site name, base URL, featured price, newsletter settings
.github/workflows/daily.yml  # daily scrape + commit; Vercel rebuilds the live site from main
```

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh            # daily job: scrape + diff + build + link check
./run.sh scrape     # only snapshot/diff  (python scripts/snapshot.py [--only clay,apollo] [--date 2026-10-20])
./run.sh build      # only build dist/ and check links
./run.sh serve      # build and serve at http://localhost:8787
```

- The scraper uses headless Chrome (`google-chrome` or `chromium` on PATH) for pages marked `"fetch_method": "chrome"`, then falls back to a browser-fingerprint HTTP client (`curl_cffi`) and plain HTTP. Pages marked `"impersonate"` (sites behind a Cloudflare TLS-fingerprint challenge, e.g. Findymail) try `curl_cffi` first; pages marked `http` try plain HTTP first. If every method fails, the run logs a hidden `fetch_failed` entry (all reasons kept) and the site keeps showing the last good data. Some sites (Findymail) challenge GitHub Actions IPs regardless of fingerprint; for those, run `python scripts/snapshot.py --only findymail` from another network and commit the snapshot. A later CI run the same day keeps a good same-day snapshot rather than overwriting it with a failure. A full run with 6 workers takes about 40 seconds.
- Running the scraper twice on the same date is safe: entries for that date are replaced, not duplicated.
- **Price changes.** When a price point appears or disappears, the scraper writes a `price_change` entry to `changes.json`, including the diff. Changed wording on the pricing page is logged as `copy_change`. The structured plan tables in `tools.json` are curated by hand, so update the matching tool's `tiers` when a real change is flagged.
- **Affiliate links.** Add `"<tool-slug>": {"url": "...", "program": "..."}` to `data/affiliates.json`. It is the single source of truth; the build merges it into each tool and fails on unknown slugs. Active now: Klenty, Woodpecker, Prospeo. An optional `perk` string is shown next to the CTA on tool and pricing pages. To guarantee comparison pages for a tool, list partner slugs in its `compare_with` in `tools.json`; those pairs are generated first within the category quota. The site then uses it for the "Visit" button with `rel="sponsored noopener"` and an "Affiliate" label. A disclosure appears in the footer and on `/disclosure/`. `check_links.py` fails the build if any affiliate link is missing `rel=sponsored`.
- **Featured listings.** Set `"featured": true` on a tool in `data/tools.json` (all are `false` today). The build pins it first in its category table and grid and at the top of the homepage list (it stays first under any sort), shows a "Featured (paid)" badge on its card, category row and tool page, and gives its Visit links `rel="sponsored"`. `check_links.py` fails the build if a featured link is missing `rel=sponsored`.

## Buyer-intent pages (SEO)

All generated from `data/tools.json` only (no invented prices; contact-sales tools say so):
- `/tools/<slug>/` — title/H1 "<Tool> pricing (YEAR): plans, limits & annual cost", plain-English summary, at-a-glance (cheapest plan, free tier, annual discount, date checked), annual cost table, FAQ + FAQPage JSON-LD.
- `/pricing/<slug>/` — kept for old links, but canonical points to `/tools/<slug>/` and it is left out of the sitemap.
- `/alternatives/<slug>/` — same-category tools sorted by entry price, free-tier filter, links to tool + compare pages, FAQ.
- `/best/` — roundups per category: cheapest, best free, annual-vs-monthly pricing, plus a cross-category free-tools page; FAQ on each.
- Category pages gained a free-tier filter, guide links, alternatives links and an FAQ.

## Known limitations (v1)

- **Prices vary by visitor location.** Some vendors (RocketReach, HubSpot) localise by country. The first CI run (US) re-baselined everything, and RocketReach and HubSpot plan tables now use the USD figures it captured.
- **Prospeo** blocks plain-HTTP fetches from some networks; the CI headless-Chrome fetch works.
- **Diffs can be noisy.** Promo banners and A/B tests can trigger `copy_change` entries. Review them before they go into the newsletter.
- **"From $X/mo" is the lowest listed paid price.** It may be an annual or per-seat price. Each pricing table shows monthly and annual prices separately.

## Live hosting (Vercel)

Live at https://gtmstack-tracker.vercel.app/. The public site is a static export of `dist/`, rebuilt on every push to `main`.

`.github/workflows/daily.yml` runs daily at 02:30 UTC (08:00 IST), and also on manual dispatch and on code pushes to `main`. A scheduled or manual run does four things in order:
1. Snapshots and diffs every pricing page.
2. Commits `data/` changes back to `main` as `gtmstack-bot`.
3. Builds the site, checks links, and writes GitHub Pages redirect stubs (`pages-dist/`).
4. Deploys those stubs with `actions/deploy-pages`, so the old GitHub Pages URL forwards visitors (meta refresh + canonical) to the matching page on the new host. GitHub Pages cannot send HTTP 301s.

A code push skips the scrape and only rebuilds and deploys the redirects. Vercel builds the real site from the same commit (install `jinja2`, run `python scripts/build.py`, output `dist/`).

**First CI run = new baseline.** The runner sits in a different region from the box that made the original baseline, so some vendors show other currencies. When `data/ci_baseline.json` is missing, the scraper runs with `--rebaseline`: it saves snapshots but logs no diffs, then creates the marker. Delete the marker to re-baseline again, or run `python scripts/snapshot.py --rebaseline` by hand.

## Custom domain

Set `base_url` in `site.json` (or `SITE_URL` at build time) to the real domain so canonicals and the sitemap stay correct, then add the domain in the Vercel project. The GitHub Pages redirects will keep sending the old URLs to whatever `base_url` is.


## Newsletter provider options (not set up)

| Provider | Free tier (check current terms) | Notes |
|---|---|---|
| beehiiv | Free up to 2,500 subscribers | Built-in ad network and referral program; good fit for sponsor revenue |
| Buttondown | Free up to 100 subscribers | Markdown-native, simple embed form; cheap paid tiers |
| Kit (ConvertKit) | Free up to 10,000 subscribers (limited features) | Strong automations; sponsor network |
| MailerLite | Free up to 500–1,000 subscribers | Cheap, good forms |
| Substack | Free (takes 10% of paid subscriptions only) | Least control over branding and domain |

**Connected: beehiiv** (https://gtmstack.beehiiv.com). Settings are under `newsletter` in `site.json`. The full embed (`v3/loader.js`) appears only on the homepage and `/newsletter/`. The footer, tool pages and vs pages use a light "Subscribe free" button that links to the subscribe page, and each embed has a noscript fallback link. beehiiv's `attribution.js` loads once per page, async, in `<head>`.

## Monetization hooks

- Affiliates: Instantly (reported 20–40% recurring), Smartlead (15–35%), Clay (20%), and others. Join each program, then paste the links into `affiliate_url`.
- Paid featured listing: `/get-featured/` offers a $99/month launch price for the first 5 sponsors (pinned spot at the top of the category, Featured badge, weekly newsletter mention). Price lives in `site.json`. Vendors can reach GTMStack via [@GTMStackHQ](https://x.com/GTMStackHQ) on X.
- Newsletter sponsor slot: rates on request; the draft issue invites sponsors to reply.

## Open pricing dataset (CC BY 4.0)

The pricing data behind the site is published as open data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/):

- CSV, one row per plan: [`data/pricing.csv`](data/pricing.csv), also live at https://gtmstack-tracker.vercel.app/data/pricing.csv
- JSON, full tool records: https://gtmstack-tracker.vercel.app/data/tools.json
- Real price and plan changes: https://gtmstack-tracker.vercel.app/data/changes.json
- Monthly Pricing Index (November 2026): https://gtmstack-tracker.vercel.app/indexes/2026-11/ — frozen CSV [`data/pricing-index-2026-11.csv`](data/pricing-index-2026-11.csv) (same columns as `pricing.csv`, CC BY 4.0, cite GTMStack Tracker)
- Monthly Pricing Index (October 2026): https://gtmstack-tracker.vercel.app/indexes/2026-10/ — frozen CSV [`data/pricing-index-2026-10.csv`](data/pricing-index-2026-10.csv) (same columns as `pricing.csv`, regenerated from `tools.json` plan rows for that index filename)

Columns: `tool_id, tool, category, website, pricing_url, pricing_status, plan, monthly_usd, annual_monthly_usd, limits, note, billing_note, has_free_plan, date_checked`. Blank prices mean the vendor doesn't publish one (contact sales). The file is rebuilt on every daily run. Please credit "GTMStack Tracker" with a link to https://gtmstack-tracker.vercel.app/.
