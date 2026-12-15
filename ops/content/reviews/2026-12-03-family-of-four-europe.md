---
draft: ops/content/drafts/2026-12-03-family-of-four-europe.md
reviewer: content-reviewer
reviewed_at: 2026-12-03 (round 1)
verdict: FIX
total: 9/12
---

# Review: family-of-four-europe (Facebook link post, A/B on line 1)

Score total meets the PASS floor, but fixes 1-3 are factual and blocking, so the verdict is FIX.

## Fact check (re-run 2026-12-03, data/plans.db read-only + local /api/esim/compare + live provider pages)

| Claim | DB / source today | Result |
|---|---|---|
| 10GB / 7 days Europe 19.62 per person, x4 = 78.48 (esimgenius, 31 countries) | global_plans 19.62 = 6.00 USD, 10GB, 7d; coverage `ESIMGENIUS_EUROPE` 31 named countries; on the compare page (3rd row). 4 x 19.62 = 78.48. | TRUE. (Cheaper 10GB rows exist in the DB, e.g. terminalesim 31-area 13.70 / 31d, but the copy does not claim "cheapest".) |
| 5GB, 35 countries, 30 days 8.93 per person, x4 = 35.72 (terminalesim) | 8.93 = 2.73 USD, confirmed live. 4 x 8.93 = 35.72. | Price TRUE, coverage NOT VERIFIABLE: Terminal labels it "35 areas", its product page lists no destinations, and our `TERMINAL_EUROPE` list is shared by all Terminal Europe tiers. |
| Family package from 279 (golan FAMILY MINI: 30GB + 4 x 5GB gift, 100 min, 14 days) | abroad_plans 279, 14d, 30GB, 100 min, extras "4 חבילות של 5GB במתנה". | TRUE. |
| Partner family 299 (50GB shared, 300 min, 30 days, 2-10 lines) | abroad_plans 299, 30d, 50GB, 300 min. | TRUE. (Unnamed 5th family package at 299 = pelephone; correctly not named.) |
| "ההפרש: בערך 200" | 279 - 78.48 = 200.52 | TRUE vs family packages. BUT Cellcom's targeted page lists 49.9 (10GB, 14d) and 29.9 (5GB, 14d) per line, eligibility unknown: 4 x 49.9 = 199.60 for 10GB each. If those are open to the reader, "family package from 279" is not the cheapest carrier route for four people, and the post does not say these were excluded. |
| "no carrier package cheaper than eSIM for data only (Europe)" | Checked every abroad_plans data row against the cheapest Europe eSIM with >= GB and >= days: eSIM cheaper in all 66 rows, including both Cellcom targeted rows and the annual Golan 12GB (airalo 20GB / 365d 130.82 vs 279). | TRUE, fair as worded. |
| Day mismatch | eSIM 7d vs family 14d / 30d. No 7-day family package exists in abroad_plans. | Fair comparison, but the copy never states the 14-30 days (only the reviewer notes do). |

Links: `https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=אירופה`, utm_source=facebook + unique campaign per variant, host HTTP 200. Link in the body follows analyst instruction 2 (newer than the skill's first-comment rule). OK.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 1 | Arithmetic and prices correct; unverifiable 35-country claim; package days omitted from the copy; Cellcom per-line targeted offers not disclosed against a "carrier from 279" framing. |
| 2 | Compliance | 1 | BiDi lint passes; no em-dash; affiliate disclosure; no logos; no Pelephone brand; gender-neutral. Deduction: פרסומת sits on line 2, after the hook, while the TikTok / IG drafts open with it. |
| 3 | Hook | 2 | Pattern #2 (family multiplication) with brief evidence, closed with #3 (honest verdict). |
| 4 | Clarity | 1 | Two eSIM options (10GB and 5GB) plus a carrier range plus a 4-line caveat: two competing numbers before the CTA. |
| 5 | Platform fit | 2 | Link in body, 1200x630 card, Tue-Thu midday slots, calendar entry deferred until Alon approves. |
| 6 | Test design | 2 | One variable (line 1), same hour, both inside the FB prior. |

**Total 9 -> FIX** (blocking facts).

## Fix list

1. **Line 52 + front matter lines 20-24 (blocking).** Delete line 52 (best for clarity). If the creator wants a light-use option, replace it with the verifiable esimgenius row: `גלישה קלה יותר? 5GB לכל אחד ל-7 ימים: 9.81 ש"ח לאדם, 39.24 ש"ח לכולם.` (esimgenius `אירופה – 5GB – 7 ימים`, 3.00 USD, 31 countries, confirmed live on esimgenius.ai/europe), because Terminal publishes no country list for its "35 areas" tier.
2. **Line 53 (blocking).** Replace with: `חבילה משפחתית של מפעיל ישראלי: 279 עד 299 ש"ח (ל-14 עד 30 יום, 30-50GB, כולל דקות שיחה).` because the eSIM side is 7 days and the reader must see the carrier side is longer (no 7-day family package exists today).
3. **After line 54 (blocking).** Add: `לא כללנו חבילות ממוקדות שסלקום מציעה רק לחלק מהלקוחות (מ-29.9 ש"ח לקו), כי תנאי הזכאות שלהן לא מפורסמים.` because 4 x 49.9 = 199.60 (10GB / 14d each) sits between the two sides and would make "ההפרש בערך 200" misleading for an eligible family. Add the two Cellcom rows to the front-matter sources. Line 56's verdict stays: the eSIM still wins on data even against those rows.
4. **Lines 48-49 and 69 (פרסומת first).** Variant A line 1: `פרסומת | ארבעה eSIM לאירופה: 78.48 ש"ח. חבילה משפחתית של מפעיל: מ-279 ש"ח.` Line 2: `בדקנו לפני החג, על נתונים של היום (3.12.2026):`. Variant B line 1: `פרסומת | כמה עולה גלישה לארבעה אנשים לשבוע באירופה?`. The prefix is identical in A and B, so the test variable is unchanged.
5. **Line 76 (image, left column small print).** `נפח משותף 30GB + 4 חבילות 5GB, כולל 100 דקות, ל-14 יום` so the card carries the same day disclosure as the text.
6. Re-run 19.62 / 279 / 299 the morning of each post (Tue 12-08 and Wed 12-09).

---

# Round 2 (final), 2026-12-03

**Verdict: PASS, 11/12** (Facts 2, Compliance 2, Hook 2, Clarity 1, Platform fit 2, Test design 2).

Re-verified in data/plans.db (read-only):
- esimgenius Europe 5GB/7d = 9.81 ILS (3.00 USD): 4 x 9.81 = 39.24 OK.
- esimgenius Europe 10GB/7d = 19.62 ILS (6.00 USD): 4 x 19.62 = 78.48 OK.
- golan FAMILY MINI = 279 (30GB, 14d). partner חופשה משפחתית = 299 (50GB, 30d). "ל-14 עד 30 יום" is correct.
- Cellcom targeted rows: 29.9 (5GB/14d) and 49.9 (10GB/14d), terms_url NULL. 4 x 49.9 = 199.60 OK.

Line 61 says the eSIM is cheaper even against the Cellcom rows. It still holds when the eSIM is matched to 14 days with known coverage, without Terminal: 4 x esimgenius 20GB/15d (35.98) = 143.92 < 199.60, and bnesim 5GB/30d at 21.24 < 29.9. Line 63 ("no carrier package cheaper for data only") was re-checked the same way and holds. BiDi lint passes, no em-dash, פרסומת opens line 1 in both variants.

Round 1 fixes:
1. Terminal 35-area line replaced by esimgenius 9.81 / 39.24: DONE.
2. Carrier days stated in text and image: DONE.
3. Cellcom targeted offers disclosed: DONE.
4. פרסומת first in A and B: DONE.
5. Image small print "ל-14 יום": DONE.

Non-blocking:
- Clarity stays at 1. The post now carries four numbers before the CTA (78.48 / 39.24 / 279-299 / 199.60). If Alon wants it shorter, line 58 (the 5GB option) is the one to drop.
- Front matter line 44 still justifies the claim with the Terminal 8.93 row. This is internal only; update it to bnesim 21.24 (5GB/30d) for the ledger.
