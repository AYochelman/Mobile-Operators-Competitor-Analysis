---
draft: ops/content/drafts/2026-12-03-ski-week-data.md
reviewer: content-reviewer
reviewed_at: 2026-12-03 (round 1)
verdict: PASS
total: 9/12
---

# Review: ski-week-data (Instagram carousel, A/B on slide 1)

## Fact check (re-run 2026-12-03, data/plans.db read-only + local /api/esim/compare + live provider page)

| Claim | DB / source today | Result |
|---|---|---|
| Austria, Italy, France, Switzerland, Bulgaria: 9.81 ILS, 5GB, 7 days (esimgenius) | global_plans: all five 9.81 ILS = 3.00 USD, 5GB, 7d, 17:15:40; cheapest ski-week row in each (next: bytesim / voye 16.35-17.99). Live: esimgenius.ai/austria schema.org Offer "Austria eSIM · 5 GB · 7 days" 3.00 USD. /api/esim/compare?destination=אוסטריה lists it first. | TRUE |
| 10GB for 7 days in the Alps 16.35 ILS | esimgenius 10GB/7d = 16.35 for Austria, Italy, France, Switzerland (Bulgaria is 19.62, not claimed). | TRUE |
| Georgia 13.08 (5GB, 7d) | esimgenius 13.08 = 4.00 USD, cheapest. | TRUE |
| Andorra 26.56, 5GB, 30 days | bnesim 26.56 (EUR 7.49), 30d, cheapest (esimgenius 29.43 / 7d next). | TRUE ("לחודש שלם" correct) |
| Carrier 159, 7 days, 5GB + 50 min | golan SHOP & GO 159, "כלל העולם". | TRUE, cheapest publicly listed 7-day >= 5GB Europe-wide package. Cellcom's targeted 29.9 / 49.9 (14d) rows exist with unknown eligibility; not named here, see fix 3. |

Single-country plans, so no multi-country coverage question. Days and GB match the stated rule (7+ days, 5GB+). Every number equals what the linked page shows today.

Links: `https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=אוסטריה` (encoded correctly), utm_source=instagram + unique campaign per variant, host HTTP 200, `dest` honored by EsimComparePage. Correctly NOT linking /ski (route sits under the login-gated AppShell). No WeSki mention. OK.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 2 | All six figures re-queried and matching; one spot-checked live on the provider site; data-only vs minutes disclosed on slide 7. |
| 2 | Compliance | 2 | BiDi lint passes on all 11 blocks; no em-dash; פרסומת opens the caption; affiliate disclosure; no WeSki; no logos; no Pelephone brand; gender-neutral ("יוצאים", "בודקים"). |
| 3 | Hook | 1 | Pattern #6 + #9 with brief evidence. Variant B leads with a number but with no contrast on the cover (9.81 vs nothing); variant A is the generic question the insights rank below number-first. Acceptable as the test. |
| 4 | Clarity | 2 | One number per slide, one CTA, the rule is stated on slide 2. |
| 5 | Platform fit | 1 | 8 slides at 1080x1350, 4 hashtags, story sticker as the tappable link (correctly noting IG comment links are not clickable). Line 110 is out of date: the IG profile grid now crops to 3:4, not 1:1. |
| 6 | Test design | 1 | One variable (slide 1). Sun 20:30 vs Tue 20:30: the Sunday slot is outside the prior and is an avoidable confound. |

**Total 9, all >= 1 -> PASS** (apply fixes 1-2 before scheduling; 3-4 optional).

## Fix list

1. **Line 133 (slots).** Move to A Tue 2026-12-08 20:30 and B Wed 2026-12-09 20:30 (both in the IG Tue-Thu evening prior, same hour), each with its own story link sticker that day, because the Sunday slot adds a confound the test does not need. Hanukkah ski departures still run through 12-12.
2. **Line 110 (crop).** Replace "IG crops 4:5 to 1:1 in the grid" with "the profile grid crops to 3:4: keep slide-1 text inside the central 3:4 area", because the 1:1 grid is gone.
3. Optional, slide 7 small print (line 101): `כוללת 50 דקות שיחה. ה-eSIM: גלישה בלבד. לא כללנו מבצעים ממוקדים לחלק מהלקוחות.` Keeps the carrier framing consistent with the TikTok and Facebook drafts (Cellcom's targeted page lists 29.9 / 5GB and 49.9 / 10GB for 14 days, eligibility unknown).
4. Optional, slide 1 B (line 62-63): to give the number a contrast without touching A, `שבוע סקי באוסטריה:` / `9.81 ש"ח לגלישה, לא 159` is stronger. If adopted, A stays a question, so the variable remains "question vs number".
5. Re-run the five esimgenius rows and the Andorra row the morning of each post (the draft says so; keep it).
