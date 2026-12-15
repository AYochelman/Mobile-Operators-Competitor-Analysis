---
draft: ops/content/drafts/2026-12-06-data-tier-10-agorot.md
reviewer: content-reviewer
reviewed_at: 2026-12-06 (round 2, draft revision 1)
verdict: PASS
total: 12/12
---

# Review: data-tier-10-agorot (Facebook, A/B on line 1), round 2

## Fact re-check (2026-12-06, GET http://127.0.0.1:5000/api/mobile/compare, updated_at 2026-12-06T07:31:10)

Rule: single line, smartphone (not data-only), not kosher, not price_conditional.

| Claim | Live row | Result |
|---|---|---|
| Above 100GB, cheapest: 25.9 / 170GB 5G (019 "הגזמנו"), "מחיר קבוע לכל החיים" per carrier | mobile019 הגזמנו 25.9 / 170GB; next rami_levy 800GB 26.0, 250GB 26.9 | TRUE |
| 800GB: 26, 24 months then 31.90, one-time 29.90 | rami_levy 800GB ULTRA 26.0, info text unchanged | TRUE, cheapest >=300GB too (next xphone 29.9 / 500GB) |
| Unlimited 5G 35 (We-Com) | wecom גלישה חופשית 5G 35.0 | TRUE |
| "עשר אגורות" in the monthly price | 26.0 - 25.9 | TRUE |

## Round 1 fixes, checked against revision 1

| # | Round 1 fix | Status |
|---|---|---|
| 1 | Line 58: drop "ואף מפעיל לא משלם לנו" (blocking) | DONE: `המחירים נבדקו ב-6.12.2026. בעמוד אין קישורי שותפים.` |
| 2 | Line 1 A: "ההפרש במחיר החודשי" | DONE: `פרסומת | עשר אגורות. זה ההפרש במחיר החודשי בין 170GB ל-800GB.` |
| 3 | Image row 2 carries the 29.90 fee | DONE: `נפח 800GB, ל-24 חודשים, אחר כך 31.90, דמי מעבר 29.90` |
| 5 (optional) | "בדקנו הבוקר" | DONE: "בדקנו את המחירונים...". |

Compliance re-checks: BiDi lint on A and B OK; no em-dash, no src=esim, no mocaintel; A and B links HTTP 200 on the Netlify host with unique utm_campaign; "פרסומת |" opens line 1 in both; promo terms (24 months, 31.90, 29.90 fee) disclosed in text and image; gender-neutral; no Pelephone brand. Link in the body is the accepted 2026-12-03 exception.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 2 | All numbers re-verified live; headline now limited to the monthly price. |
| 2 | Compliance | 2 | Unverifiable claim removed; disclosure complete. |
| 3 | Hook | 2 | Concrete surprising number, brief #2 + SEO angle 1. |
| 4 | Clarity | 2 | Three tiers, one moral, one link. |
| 5 | Platform fit | 2 | FB link post + card, Tue-Thu midday, one post a day. |
| 6 | Test design | 2 | Only line 1 differs, same hour, unique campaign per variant. |

**Total 12 -> PASS.** Ready for Alon.

## Remaining notes (non-blocking)

1. Re-read `/api/mobile/compare` the morning of each post (12-08 / 12-10); if 25.9, 26, 35 or the 24-month terms change, the "עשר אגורות" line goes and the review must be re-run. Update the check date on the last line if the numbers are re-read.
2. The FB calendar entry goes in only after Alon approves (as the draft says).
