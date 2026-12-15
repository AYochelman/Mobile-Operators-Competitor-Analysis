---
platform: instagram (carousel; can become a 20s TikTok later with the same variable)
format: carousel, 6 slides (1080x1350)
hook_pattern: "hooks brief #1 (NEW): 'install at home, activate at the gate' pre-flight how-to"
test_variable: "slide1_hook (A = instruction 'מתקינים eSIM בבית, לא בשדה', B = fear 'נחתתם ואין אינטרנט?'). Slides 2-6, caption and slot hour identical"
angle: "After buying: three steps so the eSIM works the minute you land (install on home Wi-Fi, label the line, switch on at landing with roaming only on the eSIM line), closed with one live price for a winter trip to Japan"
utm:
  A: utm_source=instagram&utm_campaign=instagram_install-at-home-japan-a
  B: utm_source=instagram&utm_campaign=instagram_install-at-home-japan-b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%99%D7%A4%D7%9F&utm_source=instagram&utm_campaign=instagram_install-at-home-japan-a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%99%D7%A4%D7%9F&utm_source=instagram&utm_campaign=instagram_install-at-home-japan-b
link_placement: "Bio link set to that variant's URL on its posting day + same-day story link sticker (IG comment links are not tappable)."
data_checked_at: "2026-12-13 21:33:58 +02:00 (GET http://localhost:5000/api/esim/compare?destination=יפן, feed updated_at 2026-12-13T17:11:39, fx usd 3.324)"
overlap_check: "Not a repeat of 2026-12-06-esim-precheck-carousel: that one is BEFORE buying (EID, unlocked, validity). This one is AFTER buying (install timing, line label, which line roams). Validity is mentioned once as small print because installing early can start the clock with some providers."
factual_basis: "Install before the flight on Wi-Fi and switch on after landing: Cellesim winter guide and TheMarker eSIM guide (hooks brief #1 sources) and the page's own help copy ('מתקינים עוד לפני הטיסה ונוחתים כבר עם אינטרנט'; 'וואטסאפ והמספר מהבית ממשיכים לעבוד במקביל' in EsimComparePage.jsx). Roaming toggle wording is hedged ('אם הספק מבקש') because providers differ."
status: draft
revision: 1
revision_log: "r1 (2026-12-13, review round 1): slide 6 and caption now say 'בכ-9 ש\"ח' (the page rounds 8.98 to ₪9) and tell the reader to pick the 'חודש' chip (the page opens on 'שבוע', which hides 30-day plans); slide 2 mentions installing from the provider's app; hashtag line reworded; success metric named; posting-morning check that the row is visible under 'חודש'. Price unchanged."
success_metric: "Primary: saves per reach (IG Insights), the natural metric for a how-to carousel. Secondary: story link-sticker taps and destination picks in esim_events for utm_campaign=instagram_install-at-home-japan-a|b. Directional only: Tue vs Thu, n=1 pair."
---

# Install at home, switch on at landing - Instagram carousel (A/B on slide 1)

## Slides

**Slide 1, variant A (instruction)**
```
מתקינים eSIM בבית,
לא בשדה התעופה.
```

**Slide 1, variant B (fear)**
```
נחתתם,
ואין אינטרנט?
```

**Slide 2**
```
שלב 1: בבית, על Wi-Fi
סורקים את ה-QR מהמייל, יום-יומיים לפני הטיסה.
```
Small print (first line): `אצל חלק מהספקים מתקינים מהאפליקציה שלהם.`
Small print: `כדאי לבדוק בתנאי הספק אם התוקף מתחיל כבר בהתקנה.`

**Slide 3**
```
שלב 2: נותנים לקו שם
למשל "טיול", כדי לא להתבלבל בין הקווים.
```

**Slide 4**
```
שלב 3: נוחתים ומדליקים
מפעילים את קו ה-eSIM ובוחרים בו לגלישה.
נדידה: רק בקו ה-eSIM, אם הספק מבקש.
```

**Slide 5**
```
בקו הישראלי: נדידת נתונים כבויה.
ככה לא גולשים בטעות על חבילת המפעיל.
וואטסאפ ממשיך לעבוד על אותו מספר.
```

**Slide 6 (price + CTA)**
```
טסים ליפן בחופש?
בדף יש 5GB לחודש שלם בכ-9 ש"ח (בוחרים "חודש")
נבדק ב-13.12.2026
הקישור בביו, שומרים לטיסה הבאה
```

Design: big step number per slide (1 / 2 / 3), drawn icons (house + Wi-Fi, tag, plane). No screenshots of any phone maker's settings screen, no provider or carrier logos. Text in the central 3:4 area of each slide (profile grid crop), max about 12 words per line block.

## Caption (same for A and B)

```
פרסומת | שלושה שלבים כדי שה-eSIM יעבוד ברגע הנחיתה.
אחד: מתקינים בבית, על Wi-Fi, יום-יומיים לפני הטיסה (ובודקים מתי מתחיל התוקף).
שתיים: נותנים לקו שם, כדי לא להתבלבל.
שלוש: בנחיתה מדליקים את קו ה-eSIM לגלישה, ובקו הישראלי משאירים את נדידת הנתונים כבויה.
טסים ליפן? בדף יש היום 5GB לחודש שלם בכ-9 ש"ח, בבחירת "חודש" (נבדק ב-13.12.2026).
הקישור בביו. בדף יש קישורי שותפים, בלי עלות נוספת לכם.
טיפים לטיסה: #eSIM #טיפים_לטיסה #יפן
```

## Suggested posting slots

IG Tue-Thu evening prior: A Tue 2026-12-15 20:30, B Thu 2026-12-17 20:30 (same hour). One IG feed post per evening: the Reels of `ski-ladder-austria` are on Wed 12-23 / 12-30, so no clash. If the chief also revives `2026-12-06-esim-precheck-carousel`, run it the week after this one, never the same evening. Re-read the Japan row the morning of each post; if it no longer rounds to ₪9, update slide 6 and the caption. Also open the link on a phone that morning and confirm the 30-day row is still visible after tapping "חודש" (the feed is capped per provider, so a new terminalesim tier could push it out). Success metric (see front matter): saves per reach, then sticker taps and destination picks per utm_campaign.

## Prices used

| Price | Provider | Plan | GB / days | Source call | Read at |
|---|---|---|---|---|---|
| 8.98 ש"ח (2.70 USD), page shows ₪9 under the "חודש" chip | terminalesim (Terminal eSIM) | `יפן – 5GB – 30 ימים` | 5GB / 30 | GET http://localhost:5000/api/esim/compare?destination=יפן (row is in the feed, so it is on the page); same row in data/plans.db global_plans, scraped_at 2026-12-13T17:11:39, which is also the lowest Japan row with >= 7 days and >= 5GB in the DB | 2026-12-13 21:33:58 +02:00 |

Context, not quoted: the cheapest exactly-7-day 5GB Japan row on the page is bytesim 21.61 ש"ח; the copy says "בדף יש" (there is), not "הכי זול", because under the page's "שבוע" chip the 30-day row is not in the band and daily rows (terminalesim `יפן – 3GB ליום` 8.41) sort above it. No Breeze row used.

## Why this should work

- Hooks brief #1 (NEW): utility plus saveability, removes the main fear ("it will not work when I land"), with the brief's own A/B variable (instruction vs fear). The brief notes it is safe even if data moves, since only one price is quoted.
- Performance insights: nothing has been published, so a saveable how-to is a low-risk first IG post that still carries a unique utm_campaign per variant ("Do more" 1 and 3).
- Japan is in the SEO report's winter long-haul list and is a different destination from every other waiting draft (Austria, Italy, Europe, USA, UAE, Georgia).
- Lessons (high): Netlify host only, utm_source/utm_campaign, every Hebrew line opens with a Hebrew word.
