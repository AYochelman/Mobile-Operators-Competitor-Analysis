---
platform: facebook
format: link post + static image (1200x630)
hook_pattern: "hooks brief #3 (gap: carrier roaming package vs eSIM for the same week), performance-insights 'Try next' 2"
test_variable: "first_line gap unit (A = gap in ILS '149 ש\"ח', B = gap in percent '94% פחות'). Same sentence frame, line 2 onward, link target, image and slot hour identical"
angle: "A winter week in Italy (Dolomites or a city break), 5GB: eSIM 7 days vs the cheapest 7-day carrier package that covers Italy, with an honest 'when the carrier wins' paragraph"
utm:
  A: utm_source=facebook&utm_campaign=facebook_roaming-gap-italy-a
  B: utm_source=facebook&utm_campaign=facebook_roaming-gap-italy-b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%98%D7%9C%D7%99%D7%94&utm_source=facebook&utm_campaign=facebook_roaming-gap-italy-a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%98%D7%9C%D7%99%D7%94&utm_source=facebook&utm_campaign=facebook_roaming-gap-italy-b
link_placement: "In the body (analyst instruction, accepted by the reviewer for the 12-03 family post). If the chief prefers the skill's first-comment rule, move the link line to the first comment unchanged."
data_checked_at: "2026-12-13 21:33-21:36 +02:00 (GET http://localhost:5000/api/esim/compare?destination=איטליה, feed updated_at 2026-12-13T17:11:39, fx usd 3.324; GET http://localhost:5000/api/abroad-plans read 21:36:26, rows scraped 2026-12-13T17:02:36)"
math: "149.03 = 159 - 9.97, written as 149 ש\"ח. Percent = 149.03 / 159 = 93.7%, written as 94%."
rule_used: "eSIM side: the Italy row with exactly 7 days and 5GB on the compare feed (no 'cheapest eSIM' claim). Carrier side: cheapest abroad_plans row with exactly 7 days and >= 5GB whose coverage includes Italy (COUNTRIES_GOLAN contains איטליה). Checked: Golan TAVERNA TRIP 129 (Cyprus + Greece only), hotmobile Easy Trip 159 (4GB), mobile019 160 (8 days), partner Connect 209 (10GB). So 'הזולה שמצאנו לשבוע עם 5GB' is true for 159"
status: draft
revision: 1
revision_log: "r1 (2026-12-13, review round 1): Cellcom sentence rewritten to 'we did not find published eligibility terms' and names both rows (29.9 / 5GB / 14d and 49.9 / 10GB / 14d), moved to just above the link; text and image both use the exact 9.97 (consistency note added: the page displays it as ₪10); success metric named; re-read rule extended for the Cellcom rows. Prices unchanged."
success_metric: "Primary: link clicks per reach (FB Insights) for each variant. Secondary: destination picks in esim_events for utm_campaign=facebook_roaming-gap-italy-a|b. Read 48h after each post. Directional only: Tue vs Wed, n=1 pair."
---

# Roaming vs eSIM, a winter week in Italy - Facebook (A/B on the gap unit)

## Post text, variant A (gap in ILS)

```
פרסומת | 149 ש"ח. זה ההפרש על שבוע גלישה באיטליה.
בדקנו היום (13.12.2026) שבוע באיטליה עם 5GB:
ב-eSIM: 9.97 ש"ח ל-7 ימים (eSIM Genius).
בחבילת חו"ל של מפעיל ישראלי: 159 ש"ח ל-7 ימים. זו החבילה הזולה שמצאנו לשבוע עם 5GB שמכסה את איטליה.
הוגן לציין: בחבילת המפעיל יש גם 50 דקות שיחה, וה-eSIM הוא גלישה בלבד.
צריכים יותר גלישה? 10GB לשבוע ב-eSIM: 16.62 ש"ח.

מתי חבילת המפעיל עדיפה?
כשצריכים הרבה שיחות רגילות,
כשהטלפון לא תומך ב-eSIM,
או כשממש לא בא לכם להתקין כלום לפני הטיסה.

לא כללנו את חבילות סלקום ב-29.9 ש"ח (5GB ל-14 יום) וב-49.9 ש"ח (10GB ל-14 יום), כי לא מצאנו פרסום של תנאי הזכאות שלהן. גם מולן ה-eSIM זול יותר.

כל הספקים לאיטליה, מתעדכן פעמיים ביום:
https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%98%D7%9C%D7%99%D7%94&utm_source=facebook&utm_campaign=facebook_roaming-gap-italy-a
בדף יש קישורי שותפים, בלי עלות נוספת לכם.
```

## Post text, variant B (gap in percent): only line 1 changes

```
פרסומת | 94% פחות. זה ההפרש על שבוע גלישה באיטליה.
```
(Same frame and same `פרסומת |` prefix; only the unit of the gap changes. Lines 2 onward identical to A; the link uses `utm_campaign=facebook_roaming-gap-italy-b`.)

## Suggested image (1200x630, MOCA palette, no carrier or provider logos)

Two columns, Hebrew first:
- Right: `חבילת eSIM לשבוע באיטליה` / big `9.97 ש"ח` / small `גלישה של 5GB, 7 ימים`
- Left: `חבילת חו"ל של מפעיל` / big `159 ש"ח` / small `גלישה של 5GB, כולל 50 דקות, 7 ימים`
- Bottom strip: `נבדק ב-13.12.2026 | MOCA eSIM`
Price format: text and image both use the exact 9.97 (the page itself displays this row as `₪10` / `$3`; do not mix 10 and 9.97 inside the post). The image carries no gap number, so it is identical for A and B (the variable lives only in line 1). Suggested file name `2026-12-13-roaming-gap-italy.png` under the FB image dir (the designer makes it).

## Suggested posting slots

FB Tue-Thu 12:30 prior: A Tue 2026-12-15 12:30, B Wed 2026-12-16 12:30. Re-read both prices the morning of each post; if 9.97 or 159 moved, recompute line 1 for BOTH variants (ILS and percent) from the new numbers. If the Cellcom rows disappear from abroad_plans, delete the Cellcom sentence; if either drops below the eSIM price it is compared with, hold the post. Success metric (see front matter): link clicks per reach + destination picks per utm_campaign, read 48h after each post. The chief adds the calendar entries to `fb-content-calendar.json` only after Alon approves; the creator does not edit that file.

## Prices used

| Price | Provider / carrier | Plan | GB / days | Source call | Read at |
|---|---|---|---|---|---|
| 9.97 ש"ח (3.00 USD) | esimgenius (eSIM Genius) | `איטליה – 5GB – 7 ימים` | 5GB / 7 | GET http://localhost:5000/api/esim/compare?destination=איטליה (feed updated_at 2026-12-13T17:11:39); same row in data/plans.db global_plans, scraped_at 2026-12-13T17:11:39 | 2026-12-13 21:33:38 +02:00 |
| 16.62 ש"ח (5.00 USD) | esimgenius | `איטליה – 10GB – 7 ימים` | 10GB / 7 | same call | 2026-12-13 21:33:38 +02:00 |
| 159 ש"ח | golan (not named in copy) | `גולן חו"ל 5GB – 50 דק' – 7 יום` (כלל העולם, covers Italy) | 5GB + 50 min / 7 | GET http://localhost:5000/api/abroad-plans, scraped_at 2026-12-13T17:02:36; cross-checked read-only in abroad_plans | 2026-12-13 21:36:26 +02:00 |
| 29.9 ש"ח (disclosed, excluded) | cellcom | `קופצים לחו"ל` (terms_url NULL) | 5GB / 14 | read-only SQL on data/plans.db abroad_plans, scraped_at 2026-12-13T17:02:36 | 2026-12-13 21:35:45 +02:00 |
| 49.9 ש"ח (disclosed, excluded) | cellcom | `גלישה בראש שקט` (terms_url NULL) | 10GB / 14 | read-only SQL on data/plans.db abroad_plans, scraped_at 2026-12-13T17:02:36 | 2026-12-13 21:35:45 +02:00 |

No Breeze row used (last scraped 2026-12-08). No Pelephone-group brand in the post.

## Why this should work

- Performance insights "Try next" 2: FB link post, Tue or Wed 12:30, carrier roaming vs eSIM for the same winter week, gap in ILS (A) vs percent (B), linking a specific destination with `facebook_roaming-gap-...-a|b`. FB link posts naming a destination are the only historic engagement signal (~35% destination-pick rate, low confidence, about 5 posts).
- Hooks brief #3 (loss aversion with a visible number), carried over because it was never published.
- The honest paragraph and the "50 minutes" line keep the comparison fair: the claim is only what our data supports, and the targeted Cellcom rows are disclosed, as the 12-03 review required for the family post.
- Different destination and frame from the waiting `2026-12-03-family-of-four-europe` (family, Europe bundle, 14 to 30 day packages).
