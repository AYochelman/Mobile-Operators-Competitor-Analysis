---
draft: ops/content/drafts/2026-12-13-roaming-gap-italy.md
reviewer: content-reviewer
reviewed_at: 2026-12-13 21:40-21:55 +02:00 (round 1, unattended run)
verdict: FIX
total: 9/12
---

# Review: roaming-gap-italy (Facebook link post, A/B on the gap unit)

## Fact check (re-run 2026-12-13 ~21:45, GET http://localhost:5000/api/esim/compare?destination=איטליה, updated_at 2026-12-13T17:11:39, fx usd 3.324; GET http://localhost:5000/api/abroad-plans, rows scraped 2026-12-13T17:02:36; read-only data/plans.db)

| Claim | Live | Result |
|---|---|---|
| eSIM 5GB / 7 days 9.97 (eSIM Genius) | esimgenius `איטליה – 5GB – 7 ימים` 9.97 (3.00 USD); also the DB minimum for exactly 7 days and >= 5GB | TRUE. The page displays it as `₪10` / `$3`. |
| 10GB / week 16.62 | esimgenius 10GB/7d 16.62 | TRUE (page `₪17`) |
| Carrier 159, 5GB, 7 days, 50 min, covers Italy, "the cheapest we found for a week with 5GB" | golan 159, כלל העולם, COUNTRIES_GOLAN contains איטליה. TAVERNA 129 = Cyprus + Greece only (GOLAN_SPECIFIC). hotmobile 159 = 4GB, mobile019 160 = 8 days, partner 209 = 10GB | TRUE |
| Gap 149 / 94% | 159 - 9.97 = 149.03; 149.03 / 159 = 93.7% | TRUE, rounding honest |
| Cellcom 29.9 for 5GB / 14 days, "גם מולן ה-eSIM זול יותר" | cellcom `קופצים לחו"ל` 29.9 5GB/14d and `גלישה בראש שקט` 49.9 10GB/14d, terms_url NULL. 9.97 < 29.9 and 16.62 < 49.9 | Numbers TRUE. But "רק לחלק מהלקוחות" and "תנאי הזכאות לא מפורסמים" are categorical statements about a NAMED competitor that we can't prove: we only know that our scraper found no terms link. |
| "מתעדכן פעמיים ביום" | Scrape 07:30 + 17:00 | TRUE |

The per-provider cap hides nothing: the DB minimums for Italy equal the feed. Both links return HTTP 200 on the live Netlify origin, dest=איטליה preselects and utm is read by the page. On landing (default "שבוע" chip, 3GB+ data), the 9.97 row is second, after a terminalesim daily row (`3GB ליום`, ₪6 per day), so a reader finds it immediately.

Compliance: BiDi lint passes on both variants. No em-dash, no mocaintel.com, no src=esim. `פרסומת |` opens line 1 in A and B, and the affiliate disclosure is there. No Pelephone-group brand. Gender-neutral (צריכים, לכם). No Hanukkah wording. The image carries no logos and no gap number, so it is shared by A and B.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 2 | Every number and both computations verified; carrier side checked against every 7-day row. |
| 2 | Compliance | 1 | The unprovable statement about a named carrier (Cellcom's eligibility "not published", "only some customers") is a comparative-advertising risk; easy to soften. |
| 3 | Hook | 2 | Hooks brief #3 + performance-insights "Try next" 2, with the brief's own variable (ILS vs percent). |
| 4 | Clarity | 1 | One idea, one CTA, but 14 lines carrying five prices; the Cellcom sentence is the densest line and sits in the middle. |
| 5 | Platform fit | 2 | FB link post, 1200x630 card, Tue/Wed 12:30. Link in the body departs from the skill's first-comment rule; that was already accepted for the 12-03 post, and the draft offers the move. |
| 6 | Test design | 1 | One variable, but on two different days (Tue vs Wed), and no metric named. B's line 1 also adds the word "פחות", which is acceptable as part of the unit. |

**Total 9.** Verdict FIX: one compliance fix is blocking, the rest is polish.

## Fix list

1. **Line 32, blocking.** Replace with: `לא כללנו את חבילות סלקום ב-29.9 ש"ח (5GB ל-14 יום) וב-49.9 ש"ח (10GB ל-14 יום), כי לא מצאנו פרסום של תנאי הזכאות שלהן. גם מולן ה-eSIM זול יותר.` Why: "we did not find" is what our data supports (terms_url NULL), whereas "only offered to some customers" and "terms are not published" are factual claims about a named competitor that we can't verify. Naming both rows also covers the 10GB line (16.62 vs 49.9).
2. **Line 32 position (non-blocking, clarity).** Move the rewritten Cellcom sentence to just above the link (after "מתי חבילת המפעיל עדיפה?" and its three lines), so the post reads number, fairness note, when the carrier wins, then small print, then link.
3. **Lines 28 and 54 (non-blocking).** The page shows `₪10` for this row. Keep 9.97 in the text if you like, since it is the exact price, but the image's big number should be `10 ש"ח` or `9.97 ש"ח` consistently with the text. Don't mix the two. The gap math must use the same number (159 - 10 = 149 and 94% are unchanged either way).
4. **Line 61, test metric (non-blocking).** Name it: link clicks per reach (FB Insights) and destination picks for `utm_campaign=facebook_roaming-gap-italy-a|b` (esim_events), read 48h after each post. Note that it is directional only (Tue vs Wed, n=1).
5. **Re-read rule (line 61), keep.** The rule is good. Add: if the Cellcom rows disappear from abroad_plans, delete the line-32 sentence; if their price drops below the eSIM, hold the post.

## Round 2 (2026-12-13 ~22:00 +02:00, draft revision 1)

Re-check: /api/esim/compare?destination=איטליה is unchanged (updated_at 2026-12-13T17:11:39): esimgenius 5GB/7d 9.97, 10GB/7d 16.62. /api/abroad-plans is unchanged: golan 159 (5GB + 50 min / 7 days, covers Italy); cellcom 29.9 (5GB / 14 days) and 49.9 (10GB / 14 days), terms_url NULL. The gap math is unchanged: 149 ש"ח / 94%. BiDi lint is OK in both variants. No em-dash, no Hanukkah wording, no src=esim, no mocaintel.com. Both links return HTTP 200.

| Round-1 fix | Status |
|---|---|
| 1 Cellcom wording -> "לא מצאנו פרסום של תנאי הזכאות שלהן", both rows named | DONE. It is now a statement about what we found, not about Cellcom's practices; acceptable comparative wording. "גם מולן ה-eSIM זול יותר" is true (9.97 < 29.9; 16.62 < 49.9). |
| 2 Cellcom sentence moved just above the link | DONE |
| 3 One price format | DONE (exact 9.97 in text and image, with a note that the page shows ₪10) |
| 4 Success metric | DONE |
| 5 Re-read rule for the Cellcom rows | DONE (delete the sentence if they disappear, hold the post if either undercuts the eSIM) |

Scores: Facts 2, Compliance 2, Hook 2, Clarity 2 (the structure now reads number, fairness, when the carrier wins, small print, link), Platform fit 2, Test design 1 (Tue vs Wed, metric named, directional). **Total 11 -> PASS.**

Note for the chief: the link sits in the body, not the first comment (the skill's FB rule). That is accepted as in 12-03; moving it to the first comment unchanged is also fine.
