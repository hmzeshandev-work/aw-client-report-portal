# Decisions, trade-offs, and what I cut

The PRD describes a full V1: multi-client CRUD, dynamic forms, calculations,
pixel-stable PDFs in two layouts, Canva export, report history. With a 2-hour
cap I had to pick what to ship vs. what to fake. Here's the thinking.

## What I shipped (the end-to-end slice)

1. **One seeded client** — the Hartleys, a married couple with a realistic mix
   of retirement, joint, trust, and liability accounts. Set up via `seed.py`.
2. **The quarterly entry form** — pre-populated with static profile data,
   blanks for the dynamic balances, last-quarter values as placeholders,
   live JS-side math for totals. This is the screen the team will live in.
3. **Server-side calculations** in `calc.py`, pure functions, easy to unit-test.
   Two PRD rules baked in explicitly:
   - liabilities are **not** subtracted from net worth (transcript 26:15)
   - the trust is **not** folded into the non-retirement total (transcript 24:28)
4. **SACS PDF** — two pages. Page 1 is the SVG cashflow bubble diagram
   (green Inflow → red Outflow with X → blue Private Reserve). Page 2 covers
   current vs. target reserve with a progress bar.
5. **TCC PDF** — single page. Green client info bubbles, two retirement
   columns (one per spouse), non-retirement row, trust band, grand total,
   liabilities table at the bottom.
6. **Persistence** — SQLite, three tables (`clients`, `accounts`, `reports`).
   Reports store the balance snapshot as JSON so re-generation is exact.

## What I deliberately cut

| Cut | Why |
|---|---|
| Multi-client CRUD UI (add/edit/delete clients & accounts) | Not the interesting part. Schema supports it; just no UI yet. Would take ~30 min to add. |
| Auth | 3 internal users, behind their VPN/SSO. Add Cloudflare Access or Auth0 at deploy time, not in the demo. |
| Canva export | Rebecca said "we don't want to do it in either Canva or Word, ideally" (13:48). Maryann liked the *option*. I'd build it in V1.1 once we confirm priority. The export button slot is reserved in `report_summary.html`. |
| Report history list | One-DB-query feature. The schema already stores every report. Trivial to add. |
| Dropbox auto-save | Listed under "Discussed But Not Confirmed" — needs the customer to commit. |
| RightCapital / Schwab / Pinnacle / Zillow API pulls | Explicitly V2 in the PRD. Compliance + reliability blockers. |

## Things I'd flag back to the team

These are the ambiguities I made calls on. I'd surface them in the kickoff
call rather than guessing again.

1. **Exact SACS / TCC visuals.** With the 2-hour cap I built the PDF
   templates to the structural spec — section ordering, the cashflow bubble
   diagram, the net-worth chart with a variable number of account bubbles.
   Colors, font weights, and bubble proportions are my interpretation of
   that spec. Pixel-exact parity with the firm's existing templates is a
   fast iteration when working directly from the source template files.
2. **Trust in or out of net worth?** PRD acceptance criterion says
   `Grand Total Net Worth = Client 1 Retirement + Client 2 Retirement + Non-Retirement + Trust`
   (page 8). I followed that — trust *is* in the grand total but *not* in
   the non-retirement subtotal. Worth a one-line confirmation.
3. **Insurance deductibles.** The reserve target formula is
   `6 × monthly expenses + sum of all insurance deductibles`. I modeled the
   deductibles total as a single client-profile field. If they want it broken
   out (auto, home, umbrella, health), that's an account-level table change.
4. **Period labeling.** I auto-suggest "Qn YYYY" from the current date. They
   may want explicit pick (meeting date, etc.).
5. **Cents vs. rounded dollars.** I rounded everything to whole dollars in
   the PDFs — it reads cleaner at typical net-worth magnitudes. If a client
   asks where the $0.42 went, easy to flip.

## What V1.1 looks like (~1 week)

- Client CRUD UI + per-client account management
- Canva export (one-way push of generated PDF + structured data)
- Report history view with re-download
- Dropbox auto-save (if confirmed)
- Auth (Cloudflare Access or Auth0)
- Railway deploy + GitHub Actions CI

## V2 (the bigger arc)

- Zillow API for trust auto-update
- RightCapital pull (investigate first — Maryann doesn't trust it)
- Schwab — explore compliance path (the login can't be shared; maybe a
  read-only delegated session via Plaid Investments)
- Pinnacle Bank automated balance request (Plaid or scheduled secure email)
- Onboarding agent (the LEGO brick Zaki proposed at 43:36)
