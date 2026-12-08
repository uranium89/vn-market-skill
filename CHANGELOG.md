# Changelog

The version lives in `SKILL.md` frontmatter and in the top entry here. `scripts/check.py` fails when the two disagree.

## [1.4.0] 2026-12-08

- Chart report. `scripts/report.py` turns a pack into one self contained HTML page, and `scripts/chart.py` draws line, bar, scatter and sparkline charts as plain SVG with no dependency.
- Twelve report sections, Vietnamese number formatting, print to A4, no JavaScript.
- `pack.py` records the endpoints it called and the daily price series, so the appendix and the price chart come from the same data.

## [1.3.0] 2026-12-08

- Buffett and Munger filter: owner earnings, the one dollar retained test, moat and predictability scores, an inversion list, and a margin of safety bound.
- `playbooks/buffett-lens.md` and `references/buffett-munger-checklist.md`.
- Plan basis is reported as ambiguous when neither the pre-tax nor the post-tax figure matches the published plan.

## [1.2.0] 2026-12-08

- `derived.signals`: rule based labels for cash flow, capex, dividends, balance sheet and rate sensitivity.
- 68 unit tests, `check.py --live` invariants, and a Vietnamese glossary.
- Edge proxy 404s retry with a longer backoff.

## [1.1.0] 2026-12-08

- `scripts/pack.py`: one call per company for financials, peers, industry and mapped macro series.
- Eleven question company report, `playbooks/company-report.md` and `references/report-template.md`.

## [1.0.0] 2026-12-08

- First release: `scripts/fa.py`, market, company, screen and macro commands, playbooks, principles, and a checker that keeps the docs aligned with the API.
