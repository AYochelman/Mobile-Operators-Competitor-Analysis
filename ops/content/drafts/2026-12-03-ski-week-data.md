---
platform: instagram
format: carousel, 8 slides (1080x1350)
hook_pattern: "#6 checklist / utility carousel, with #9 destination-specific price"
test_variable: slide1_hook (A = question, B = number-first). Slides 2-8 and caption identical
angle: "A week of skiing: what the data costs in the top ski countries vs a carrier roaming package (hooks brief angle 2)"
utm: utm_source=instagram&utm_campaign=instagram_ski-week-data-a / instagram_ski-week-data-b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=instagram&utm_campaign=instagram_ski-week-data-a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=instagram&utm_campaign=instagram_ski-week-data-b
link_note: "The brief and the task point to /ski, but /ski is inside the login-gated dashboard (App.jsx: route under <AppShell/>, anonymous visitors are redirected to /login). Linking it would send every tap to a login wall. The link goes to the public /esim-deals with the Austria destination preselected. Chief: if /ski gets a public twin later, swap the link."
data_checked_at: 2026-12-03 (global_plans scraped_at 2026-12-03T17:15:40, abroad_plans scraped_at 2026-12-03T17:02:39)
rule_used: "'שבוע סקי' = the /ski page's own rule (SkiPage.jsx isSkiWeek): days >= 7 AND (data_gb >= 5 OR unlimited). Prices = the cheapest such deal returned by GET /api/esim/compare?destination=<country> (what the linked public page shows), cross-checked in global_plans"
fx: USD 3.27, EUR 3.546
sources:
  - number: '9.81 ש"ח - Austria, Italy, France, Switzerland, Bulgaria (5GB, 7 days)'
    carrier: esimgenius
    plan_name: '<country> – 5GB – 7 ימים (אוסטריה / איטליה / צרפת / שוויץ / בולגריה)'
    price: '9.81 ILS (3.00 USD) each'
    scraped_at: 2026-12-03T17:15:40
    query: "GET /api/esim/compare?destination=<country>, filter days>=7 and (gb>=5 or null), min price; DB: global_plans WHERE json_extract(extras,'$[0]')=<country> AND days>=7 AND (data_gb>=5 OR data_gb IS NULL) ORDER BY price"
  - number: '16.35 ש"ח - 10GB for 7 days (Austria, Italy, France, Switzerland)'
    carrier: esimgenius
    plan_name: '<country> – 10GB – 7 ימים'
    price: '16.35 ILS (5.00 USD)'
    scraped_at: 2026-12-03T17:15:40
  - number: '13.08 ש"ח - Georgia (5GB, 7 days)'
    carrier: esimgenius
    plan_name: 'גאורגיה – 5GB – 7 ימים'
    price: '13.08 ILS (4.00 USD)'
    scraped_at: 2026-12-03T17:15:40
  - number: '26.56 ש"ח - Andorra (5GB, 30 days)'
    carrier: bnesim
    plan_name: 'אנדורה – 5GB – 30 ימים'
    price: '26.56 ILS (EUR)'
    scraped_at: 2026-12-03T17:15:40
    query: "GET /api/esim/compare?destination=אנדורה (cheapest ski-week deal on the page)"
  - number: '159 ש"ח - carrier roaming, 7 days, 5GB + 50 minutes'
    carrier: golan
    plan_name: 'גולן חו"ל 5GB – 50 דק׳ – 7 יום'
    price: 159
    scraped_at: 2026-12-03T17:02:39
    query: "abroad_plans: cheapest 7-day package with >=5GB valid Europe-wide (also hotmobile Easy Trip 4GB 159; mobile019 160 for 8 days)"
suggested_slots: 'A Tue 2026-12-08 20:30, B Wed 2026-12-09 20:30 (moved from Sunday per review round 1)'
status: draft
revision: 0
---

# A week of ski data - Instagram carousel (A/B on slide 1)

No WeSki mention anywhere (operator rule for the ski content).

## Slides

**Slide 1, variant A (question)**
```
שבוע סקי באלפים.
כמה באמת עולה הגלישה?
```

**Slide 1, variant B (number-first)**
```
שבוע סקי באוסטריה:
9.81 ש"ח לגלישה
```

**Slide 2**
```
ככה בדקנו:
שבוע סקי = 7 ימים ומעלה, לפחות 5GB
```

**Slide 3**
```
אוסטריה, איטליה, צרפת, שוויץ:
מ-9.81 ש"ח לשבוע
```

**Slide 4**
```
בולגריה (בנסקו): 9.81 ש"ח
גאורגיה (גודאורי): 13.08 ש"ח
```

**Slide 5**
```
אנדורה: 26.56 ש"ח
ל-5GB, וזה לחודש שלם
```

**Slide 6**
```
סטוריז מהמסלול כל ערב?
גלישה של 10GB לשבוע באלפים: 16.35 ש"ח
```

**Slide 7**
```
לשם השוואה, חבילת חו"ל של מפעיל:
שבוע, 5GB: 159 ש"ח
```
Small print on slide 7: `כוללת 50 דקות שיחה. ה-eSIM: גלישה בלבד.`

**Slide 8 (CTA)**
```
כל המחירים לפי מדינה:
קישור בסטורי ובתגובה הראשונה
```
Small print: `נבדק ב-3.12.2026, המחירים מתעדכנים פעמיים ביום`

Design: one number per slide, big; country name above it. Keep text in the middle 80% (the profile grid crops to 3:4: keep slide-1 text inside the central 3:4 area).

## Caption

```
פרסומת | יוצאים לסקי בחנוכה? הגלישה היא החלק הכי זול בטיול, אם בודקים.
שבוע סקי (7 ימים, 5GB לפחות) ב-eSIM היום:
אוסטריה, איטליה, צרפת, שוויץ ובולגריה מ-9.81 ש"ח.
גאורגיה מ-13.08 ש"ח, אנדורה מ-26.56 ש"ח.
חבילת חו"ל של מפעיל ל-7 ימים עם 5GB: 159 ש"ח (כולל 50 דקות).
המחירים נבדקו ב-3.12.2026 ומתעדכנים פעמיים ביום.
הקישור בסטורי ובתגובה הראשונה. בדף יש קישורי שותפים, המחיר לא משתנה בגללם.
סקי בחנוכה #סקי #eSIM #אוסטריה #חופשת_סקי
```

## First comment (pinned) + story link sticker
```
כל המחירים, עם אוסטריה כבר בחירה:
https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=instagram&utm_campaign=instagram_ski-week-data-a
```
(Variant B uses `utm_campaign=instagram_ski-week-data-b`. IG links in comments are not clickable, so the story link sticker carries the same URL and is the tappable one.)

## Posting suggestion
A Tue 2026-12-08 20:30, B Wed 2026-12-09 20:30 (both inside the IG Tue-Thu evening prior, same hour), each with its own story link sticker that day. Hanukkah ski departures still run through 12-12.

## Why this should work
- Hooks brief angle 2 (ski week, what the data costs) and pattern #6 (utility carousel, saveable) plus #9 (destination-specific price beats generic).
- Insights "Try next" 2 asked for a destination price card for Hanukkah ski on IG, with utm on the live host. Done, with the link on the live Netlify origin.
- Insights instruction 2: link made tappable through the story sticker, not bio-only.
- The A/B variable is the slide-1 hook only (question vs number), per the batch rule.
- Every price is the cheapest ski-week deal the linked page shows today, by the same rule the /ski page uses, so a tap lands on the same numbers.
