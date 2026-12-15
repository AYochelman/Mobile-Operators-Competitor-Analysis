---
draft: ops/content/drafts/2026-12-13-ski-ladder-austria.md
reviewer: content-reviewer
reviewed_at: 2026-12-13 21:40-21:55 +02:00 (round 1, unattended run)
verdict: FIX
total: 9/12
---

# Review: ski-ladder-austria (TikTok + Reels, A/B on the 0:00-0:02 hook)

## Fact check (re-run 2026-12-13 ~21:45, GET http://localhost:5000/api/esim/compare?destination=אוסטריה, updated_at 2026-12-13T17:11:39, fx usd 3.324; GET http://localhost:5000/api/abroad-plans, rows scraped 2026-12-13T17:02:36; read-only data/plans.db)

The list was rebuilt with the page's own logic (EsimComparePage.jsx: `stay` default 7, band 7-13 days, `fitsData` gb >= 10 or null, rows with no day count always pass, sorted by `ils()`).

| Claim | Live | Result |
|---|---|---|
| Top 3 under "שבוע" + "רגיל": 16.62 / 26.26 / 28.26 (10 days) | esimgenius 10GB/7d 16.62, bytesim 10GB/7d 26.26, bytesim 10GB/10d 28.25 (page math: 8.50 USD x 3.324). No daily or no-day-count row gets into the top 3 at 10GB | TRUE. **But the page shows them rounded, as `₪17` / `₪26` / `₪28` (`priceMain` = `Math.round`), with `$5` / `$7.90` / `$8.50` underneath.** The overlays say 16.62 / 26.26 / 28.26, while the screen recording behind them will say ₪17 / ₪26 / ₪28. |
| Caption: "10GB: מ-16.62 ש"ח" | Lowest Austria-page row with >= 10GB and >= 7 days. The DB also has terminalesim `אירופה (31 מדינות) – 10GB – 31 ימים` at 13.93, which is not on the Austria page | TRUE for the Austria page. Unscoped, "מ-" reads like a market minimum, and that bundle undercuts it. |
| Carrier: 7-day package, 5GB + 50 min, 159 | golan `גולן חו"ל 5GB – 50 דק' – 7 יום`, כלל העולם, COUNTRIES_GOLAN contains אוסטריה. Other 7-day packages: TAVERNA 129 (Cyprus + Greece only), wecom 149 / 3GB, cellcom 149 / 2GB, hotmobile 159 / 4GB, rami_levy 169 / 2GB, partner 209 / 10GB, mobile019 160 / 8 days | TRUE, and the cheapest published 7-day package with >= 5GB that covers Austria. |
| "חצי מהגלישה" | 5GB vs 10GB | TRUE |
| Not disclosed | cellcom `קופצים לחו"ל` 29.9 (5GB / 14 days) and `גלישה בראש שקט` 49.9 (10GB / 14 days), terms_url NULL. Each would also cover a week | The spoken line "חבילת שבוע של מפעיל ישראלי עולה 159 שקל" presents 159 as what a carrier week costs, and a 14-day carrier package at 29.9 exists. The eSIM still wins (16.62 for 10GB vs 49.9 for 10GB), so this is a disclosure fix, not a false claim. |

The per-provider cap on /api/esim/compare hides nothing here: the DB minimums for Austria match the feed. The links return HTTP 200 on the live Netlify origin, the page reads `utm_campaign` / `utm_source` (EsimComparePage.jsx line 595), and dest=אוסטריה preselects. /ski is not linked (login-only): correct.

Compliance: the BiDi lint passes on all copy. The one flagged line is an inline source-call cell in the prices table, not copy. No em-dash in the copy (en-dashes appear only in the plan-name tables). No mocaintel.com, no src=esim. `פרסומת` is on screen for the whole video and opens the caption. Affiliate disclosure is there. No carrier is named, there is no aggregator name and no Pelephone-group brand. Gender-neutral (שילמתם, בוחרים). No Hanukkah wording.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 1 | Every number is right, but the overlays don't match what the recorded screen shows (₪17 vs 16.62), the caption's "מ-16.62" is unscoped, and the spoken carrier line generalises 159 without the Cellcom 14-day rows. |
| 2 | Compliance | 2 | Lint, UTM, host, פרסומת, disclosure, no brands. |
| 3 | Hook | 2 | Hooks brief #2 (ski ladder, one country, number first), with the brief's own variable (number-first vs scenario/pain). Performance-insights "Try next" 1. |
| 4 | Clarity | 1 | One idea and one CTA, but three decimal prices in 6 seconds plus a screen that disagrees with the overlay. Rounded numbers read faster on a phone. |
| 5 | Platform fit | 2 | 9:16, all text in the center safe zone, small centered end-card URL, pinned comment + story sticker (answers the low-confidence bio-link lesson). 25s is above the brief's 15-20s for screen-records but fine for TikTok. |
| 6 | Test design | 1 | Exactly one variable (0:00-0:02 hook), but A and B run on different weekends (12-19 vs 12-26, the second one inside the holiday week), and no success metric is named. |

**Total 9.** All criteria are >= 1, but fixes 1-3 change what the user hears and sees, so the verdict is FIX (light; no re-shoot of the concept).

## Fix list

1. **Lines 31, 46, 54 (and the line-5 front matter), blocking.** Use the numbers the page displays: `17 ש"ח` / `26 ש"ח` / `28 ש"ח (10 ימים)`. Variant A hook becomes `שבוע סקי באוסטריה:` / `17 ש"ח לכל השבוע`, spoken "שבע עשרה שקל לכל השבוע". Spoken 0:10-0:16 becomes "שלוש האפשרויות הזולות: 17, 26, ו-28 לעשרה ימים." Why: the production rule (line 54) says overlays follow the SCREEN, the screen shows `₪17`, and a viewer who pauses on 16.62 next to ₪17 sees a mismatch. Line 54's "If the top row is no longer 16.62" becomes "no longer ₪17".
2. **Line 47, spoken, blocking.** Replace "לשם השוואה: חבילת שבוע של מפעיל ישראלי עולה 159 שקל, עם חצי מהגלישה." with "לשם השוואה: חבילת 7 ימים עם 5GB אצל מפעיל ישראלי, הזולה שמצאנו, עולה 159 שקל. חצי מהגלישה, אבל יש בה גם חמישים דקות שיחה." The card text on line 47 can stay. Why: it scopes the claim to what we checked (exactly 7 days, published), instead of implying every carrier week costs 159.
3. **Line 63 + new line after line 64 (caption), blocking.** Line 63: `פרסומת | שבוע סקי באוסטריה, 10GB גלישה: מ-17 ש"ח בעמוד של אוסטריה, בבדיקה של היום.` Add after line 64: `לא כללנו חבילות שסלקום מציעה רק לחלק מהלקוחות (29.9 ש"ח ל-5GB ל-14 יום), כי לא מצאנו פרסום של תנאי הזכאות. גם מולן ה-eSIM זול יותר.` Why: the Europe 31-country bundle (13.93 / 10GB / 31d) undercuts an unscoped "מ-", and the Cellcom 14-day rows are disclosed the same way the 12-03 family review and today's Italy review require. Keep the line opening with a Hebrew word (it does).
4. **Line 64, optional.** `ל-5GB` is fine. If the caption gets too long for the TikTok fold, drop line 65 (the date is already on the end card) rather than the disclosure.
5. **Suggested posting slots, test metric (non-blocking).** Name the metric: sessions with `utm_campaign=tiktok_ski-ladder-austria-a|b` that reach a destination pick (esim_events), per 1,000 views, read 72h after each post. Note that the result is directional only (different weekends; 12-26 is in the holiday week).
6. **Production rule 5 (non-blocking).** Add: switch on TikTok's commercial-content disclosure ("Your brand" / promotional content) when posting, in addition to the on-screen `פרסומת` tag. On the Reels side the on-screen tag + caption is enough (own brand, no paid partner).
7. **Line 67 (cosmetic).** `סקי #סקי` repeats the word only to satisfy BiDi. `חופשת סקי: #סקי #אוסטריה #eSIM` opens with Hebrew and reads naturally.

## Round 2 (2026-12-13 ~22:00 +02:00, draft revision 1)

Re-check: /api/esim/compare?destination=אוסטריה is unchanged (updated_at 2026-12-13T17:11:39). The top 3 under "שבוע" + "רגיל" are still esimgenius 16.62 / bytesim 26.26 / bytesim 28.25, shown on the page as ₪17 / ₪26 / ₪28. /api/abroad-plans is unchanged: golan 159 (5GB + 50 min / 7 days); cellcom 29.9 (5GB / 14 days) and 49.9 (10GB / 14 days), both still terms_url NULL. BiDi lint is OK on all copy (the only flag is again the inline source-call cell in the prices table, not copy). No em-dash, no Hanukkah wording, no src=esim, no mocaintel.com. All 4 links return HTTP 200.

| Round-1 fix | Status |
|---|---|
| 1 Rounded page numbers (17 / 26 / 28) in hook A, overlays, VO, rule 1 | DONE, consistent everywhere |
| 2 Spoken carrier line scoped to "הזולה שמצאנו", 7 days, 5GB | DONE |
| 3 Caption "מ-17 ש"ח בעמוד של אוסטריה" + Cellcom disclosure ("לא מצאנו פרסום של תנאי הזכאות") | DONE; it names both rows, and "גם מולן ה-eSIM זול יותר" holds (17 < 29.9 for 5GB+, 17 < 49.9 for 10GB) |
| 5 Success metric | DONE (front matter + slots) |
| 6 TikTok commercial-content toggle | DONE (production rule 6) |
| 7 Hashtag line | DONE (`חופשת סקי: ...`) |

Scores: Facts 2, Compliance 2, Hook 2, Clarity 2, Platform fit 2, Test design 1 (one variable, metric named, different weekends acknowledged as directional). **Total 11 -> PASS.**

Cosmetic, non-blocking: the "drop the date line if the caption runs past the TikTok fold" sentence sits in the Reels section; it applies to both platforms. Re-read both sides on the recording morning as rule 1-2 say.
