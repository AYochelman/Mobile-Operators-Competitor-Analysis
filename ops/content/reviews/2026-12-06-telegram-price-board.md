---
draft: ops/content/drafts/2026-12-06-telegram-price-board.md
reviewer: content-reviewer
reviewed_at: 2026-12-06 (round 1)
verdict: PASS (copy); distribution blocked on Alon (no MOCA Telegram channel)
total: 9/12
---

# Review: telegram-price-board (Telegram pinned board + poll)

## Fact check (re-run 2026-12-06, GET http://127.0.0.1:5000/api/esim/compare?destination=<dest>, updated_at 2026-12-06T07:41:43, fx usd 3.284 / eur 3.554; data/plans.db global_plans read-only, rows scraped 2026-12-06T07:41:43)

Rule: per destination, cheapest plan with EXACTLY 7 days and >= 5GB, all providers in the DB.

| Line | Page (/api/esim/compare) | DB minimum, exactly 7d, >=5GB | Result |
|---|---|---|---|
| אירופה (31 מדינות) 9.85 | esimgenius 5GB/7d 9.85 (3.00 USD) | same (next terminalesim "2 מדינות" 13.30) | TRUE. `ESIMGENIUS_EUROPE` = 31 countries (counted today). |
| ארצות הברית 16.42 | esimgenius 16.42 (5.00 USD) | same (next bytesim 21.34) | TRUE under the rule. |
| גאורגיה 13.14 | esimgenius 13.14 (4.00 USD) | same (next bytesim 24.63) | TRUE. |
| איחוד האמירויות 29.55 | esimgenius 29.55 (9.00 USD) | same (next jetpack 32.84) | TRUE. |
| UAE 5GB a full month 21.29 | bnesim 5GB/30d 21.29 (5.99 EUR), on the page | DB minimum for >=7d UAE as well | TRUE. |

The board's own footnote ("המחיר הזול בנתונים שלנו לחבילה של 7 ימים בדיוק, גלישה בלבד") states the rule, so every line is checkable. Known gap, not a copy issue: terminalesim USA 5GB/30d 10.87 is still in the DB and still absent from /api/esim/compare, so a one-week USA traveller could pay less than 16.42 on a 30-day plan. The copy stays true because of the "7 ימים בדיוק" rule.

Links: `https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_price-board_a|b`, HTTP 200 today. No mocaintel.com; "src=esim" appears only in the reviewer-facing notes, not in any link.
BiDi lint on board and both polls: OK. No em-dash. "פרסומת |" opens the bold first line. Affiliate disclosure present. Gender-neutral ("טסים"). No Pelephone brand.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 2 | All five numbers equal the page and the DB minimum under the stated rule; "31 מדינות" verified. |
| 2 | Compliance | 2 | Lint, UTM, host, פרסומת first, affiliate disclosure. |
| 3 | Hook | 1 | Brief #9 (NEW) with the brief's own variable, but no Telegram evidence exists (no MOCA channel history). Draft drops the brief's "מול חבילת ספק" half on purpose, with a sound reason (no like-for-like carrier number). |
| 4 | Clarity | 2 | Scannable, one link, one CTA, rule stated in one line. |
| 5 | Platform fit | 1 | Format is right for Telegram, but MOCA has no Telegram channel (board task #13), so it cannot run. |
| 6 | Test design | 1 | One variable (poll options), but week 1 vs week 2 in one channel confounds the variable with the week (channel growth, holiday end). No metric named. |

**Total 9 -> PASS (copy).** Goes to Alon with status needs-alon-channel. Nothing to change in the board text.

## Fix list (non-blocking)

1. **Front matter line 5 / line 96, test metric.** Name the metric: poll votes divided by the poll's view count (Telegram shows both), compared week 1 vs week 2, and say the result is directional only (week confound). Board-link clicks per week are a secondary metric, not the poll test.
2. **Channel (Alon).** If Alon does not open a channel, do not re-target without the chief; if re-targeted to Facebook, the `**...**` markup becomes plain text, utm_source becomes facebook with a new campaign, and line 1 still opens with Hebrew.
3. **Daily edit routine (line 66 onward).** Add to the routine: when a row's cheapest exactly-7-day plan changes, also re-check the UAE "חודש שלם" line (21.29), since it is the only line not covered by the 7-day rule.
4. **Note for the chief (dev, carried from 2026-12-03).** /api/esim/compare still hides terminalesim USA 5GB/30d 10.87; the public page under-reports the market minimum for a USA week. Worth a dev look before the board runs daily.
