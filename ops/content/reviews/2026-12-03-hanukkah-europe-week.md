---
draft: ops/content/drafts/2026-12-03-hanukkah-europe-week.md
reviewer: content-reviewer
reviewed_at: 2026-12-03 (round 1)
verdict: FIX
total: 8/12
---

# Review: hanukkah-europe-week (TikTok + Reels, A/B on hook type)

## Fact check (re-run 2026-12-03, data/plans.db read-only + local /api/esim/compare + live provider pages)

| Claim | DB / source today | Result |
|---|---|---|
| eSIM Europe 8.93 ILS, 5GB, 30 days, "35 מדינות" (terminalesim) | global_plans: 8.93 ILS = 2.73 USD, 5GB, 30d, scraped 17:15:40. Live: terminalesim.com Store API and the product page both say USD 2.73. Price stable since 11-30 (8.87-9.04 with FX). | Price TRUE. Coverage NOT VERIFIABLE: Terminal calls it "Europe (35 areas)", the product page's "Supported Destinations" section is empty (checked via the site's own get_product_details call), and our `TERMINAL_EUROPE` is one 51-country list shared by every Terminal Europe tier (2 / 30 / 33 / 35 areas). We cannot say which 35, and "areas" is not "countries". |
| Carrier 159 ILS, 7 days, 5GB + 50 min, worldwide (golan SHOP & GO) | abroad_plans: 159, 7d, 5GB, 50 min, "כלל העולם", 17:02. | TRUE. Cheapest publicly listed 7-day package with >= 5GB valid Europe-wide (hotmobile Easy Trip 159 is 4GB; mobile019 160 is 8 days; golan TAVERNA 129 is Cyprus + Greece only). |
| "כמעט פי 18", "הפרש 150" | 159 / 8.93 = 17.8; 159 - 8.93 = 150.07 | Arithmetic TRUE, but depends on the anchor above. |
| Cellcom 29.9 (5GB/14d) fairness line | abroad_plans: cellcom קופצים לחו"ל 29.9, 14d, 5GB, no terms_url. Source = Cellcom "Silent_roamers-old" page (scrapers/cellcom.py, Source 2), a targeted page, eligibility unknown. | TRUE but INCOMPLETE: the same page also lists **גלישה בראש שקט 49.9 ILS, 10GB, 14 days** (no terms either). The fairness line names one of two. |
| "no carrier package beat eSIM" (implied) | Row by row, every abroad_plans data row is beaten by a Europe eSIM with >= GB and >= days. | TRUE (holds even for the two Cellcom rows). |
| Replacement anchor (see fix 1): esimgenius 'אירופה – 5GB – 7 ימים' 9.81 ILS | global_plans 9.81 = 3.00 USD; live esimgenius.ai/europe schema.org Offer "Europe eSIM · 5 GB · 7 days" price 3.00 USD; coverage `ESIMGENIUS_EUROPE` = 31 named countries; listed on /api/esim/compare?destination=אירופה (2nd row). | TRUE, verifiable, and exactly 7 days. |

Links: both use `https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=אירופה` (encoded correctly), utm_source=tiktok + unique utm_campaign, live host returns HTTP 200, `dest` is read by EsimComparePage (`_initParam('dest')`). No mocaintel.com, no src=esim. OK.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 1 | Every number matches today's data, but the headline anchor's coverage ("35 מדינות") cannot be substantiated and the Cellcom disclosure omits the 49.9 / 10GB row. |
| 2 | Compliance | 1 | BiDi lint passes on caption, comment and all overlays; no em-dash; פרסומת opens the caption; affiliate disclosure present; no logos; no Pelephone brand. Deduction: the pinned comment names a Cellcom promo with unknown eligibility using a precise ratio ("פי 3") that will change with the anchor; and TikTok's content-disclosure toggle is not mentioned although the page carries affiliate links. |
| 3 | Hook | 2 | Pattern #1 (price shock) with brief evidence, number on screen in the first 2 seconds; B is the analyst's pain family. Exactly what the insights asked for. |
| 4 | Clarity | 2 | One idea (week in Europe: carrier vs eSIM), one CTA, the caveats (calls, data-only) are on screen. |
| 5 | Platform fit | 1 | 26s, center safe zone respected, comments on. But TikTok comment URLs are NOT tappable (neither are Reels comments), so "tappable in a pinned comment" (line 97) is wrong and the end card shows no URL at all; the Reels cross-post reuses a TikTok UTM. |
| 6 | Test design | 1 | One named variable (hook type), good. Fri 20:00 vs Sat 21:00 adds day AND hour confounds; the hour one is avoidable. |

**Total 8 -> FIX.**

## Fix list

1. **Lines 16-22, 45-47, 61, 75 (anchor swap, blocking).** Replace the terminalesim 8.93 row with esimgenius `אירופה – 5GB – 7 ימים`, 9.81 ILS (3.00 USD), 31 countries, scraped 2026-12-03T17:15:40, because Terminal publishes no country list for its "35 areas" tier and a 7-day plan makes the comparison exactly like for like.
   - line 45: `שבוע באירופה: 159 ש"ח מול 9.81 ש"ח`
   - line 46: `אותם 5GB, זול פי 16` (159 / 9.81 = 16.2; also fixes the awkward "פי 18 פחות")
   - line 47 spoken: "שבוע באירופה: מאה חמישים ותשעה שקל, מול פחות מעשרה. אותם חמישה ג'יגה."
   - line 61 visual: scroll to the eSIM Genius 5GB / 7-day card (NOT "the cheapest Europe deal", which on the page is still the Terminal 8.93 card). On-screen: `ספק eSIM לאירופה, 31 מדינות` / `5GB ל-7 ימים: 9.81 ש"ח` / `גלישה בלבד, בלי שיחות`. Spoken: "eSIM לאירופה, שלושים ואחת מדינות, חמישה ג'יגה לשבוע: תשע שמונים ואחת. רק גלישה, בלי שיחות."
   - line 62: `הפרש: כמעט 150 ש"ח` / spoken "ההפרש: כמעט מאה חמישים שקל" (159 - 9.81 = 149.19).
   - line 75: `eSIM לאירופה ל-7 ימים עם 5GB: 9.81 ש"ח (31 מדינות).` Do not say "הכי זול": the page shows 8.93 above it.
   - Alternative only if the creator gets Terminal's 35-area list in writing and it covers the main Hanukkah destinations: keep 8.93 but write `35 יעדים` (not מדינות) and add the list source to the front matter.
2. **Line 87 (Cellcom fairness line).** Replace with: `למען ההגינות: בעמוד מבצעים ממוקד של סלקום מופיעות היום גם חבילות של 29.9 ש"ח (5GB, 14 יום) ו-49.9 ש"ח (10GB, 14 יום). תנאי הזכאות לא מפורסמים, ולכן לא השווינו אליהן. גם הן יקרות יותר מה-eSIM.` Because the 49.9 / 10GB row exists on the same page, and a fixed ratio ("פי 3") breaks the moment either price moves. Add the 49.9 row to the front-matter sources (cellcom `גלישה בראש שקט`, 49.9, 10GB, 14d, no terms_url).
3. **Lines 64, 86-88, 97 (link placement).** TikTok does not hyperlink URLs in comments. Keep the pinned comment (copyable), and on the 0:24-0:26 end card add the host in small centered text, mid-screen: `lucent-kulfi-f037ad.netlify.app/esim-deals`. Change line 97's claim to "copyable in a pinned comment". Ask the chief whether dev can add per-variant short redirects (the existing `/tt` redirect is tagged `utm_campaign=tiktok_bio`, so it would merge A and B and must not be used here).
4. **Line 2 (Reels cross-post).** Give the Reels version its own UTM (`utm_source=instagram&utm_campaign=instagram_hanukkah-europe-week-a|b`) carried by a same-day story link sticker, because IG comment links are not clickable and the TikTok UTM would misattribute the visits.
5. **Line 66 (production notes).** Add: switch on TikTok's content disclosure setting before posting (the page carries affiliate links; the caption's פרסומת stays).
6. **Line 93 (test design).** Post both at 20:00 (A Fri 2026-12-04 20:00, B Sat 2026-12-05 20:00) so only the day differs; keep logging the day confound.
7. Optional, line 62/68: the "15 סופגניות" joke is fine as a soft comparison; if kept after fix 1, it still holds (~10 ILS each, 149 ILS).

---

# Round 2 (final), 2026-12-03

**Verdict: PASS, 11/12** (Facts 2, Compliance 2, Hook 2, Clarity 2, Platform fit 2, Test design 1).

Re-verified in data/plans.db (read-only): esimgenius `אירופה – 5GB – 7 ימים` 9.81 ILS = 3.00 USD, 5GB, 7d, scraped 2026-12-03T17:15:40, no price change since 11-01 (the only esimgenius Europe change is the unlimited 3-day tier on 11-20). Coverage `ESIMGENIUS_EUROPE` = 31 named countries; confirmed live on esimgenius.ai/europe in round 1. golan 159 (5GB, 50 min, 7d) unchanged. 159 / 9.81 = 16.2 ("זול פי 16" OK); 159 - 9.81 = 149.19 ("כמעט 150" OK). Cellcom targeted rows 29.9 (5GB/14d) and 49.9 (10GB/14d), terms_url NULL, both now disclosed. BiDi lint passes, no em-dash.

Round 1 fixes:
1. Anchor swap to 9.81 / 31 countries / 7 days, "הכי זול" removed, scroll target = the eSIM Genius card: DONE.
2. Cellcom fairness line names both rows, no ratio: DONE.
3. Link placement: bio link per variant + host on the end card + copyable pinned comment; /tt explicitly avoided: DONE.
4. Separate Reels UTM via story sticker: DONE.
5. TikTok content-disclosure toggle: DONE.
6. Same hour (20:00 both days): DONE. The day confound remains (logged), hence Test design 1.

Non-blocking notes for Alon:
- The bio link has to be switched to the B URL on Saturday before 20:00. If it is not switched, B's visits land under campaign A.
- Re-check 9.81 and 159 on the posting morning, as the draft says.
