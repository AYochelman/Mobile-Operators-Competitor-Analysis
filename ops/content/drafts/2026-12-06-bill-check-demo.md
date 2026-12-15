---
platform: tiktok (cross-post to instagram reels with its own UTM)
format: video, screen-record of /mobile-deals?tab=bill on a phone + text overlays, 24s
hook_pattern: "hooks brief #1 (NEW): bill-check demo, curiosity + loss aversion, demonstrated product action"
test_variable: "first_frame (A = blurred photo of the sample bill, B = the tool's result card). On-screen text, voiceover, script from 0:02, caption, slot hour identical"
angle: "Upload a bill, see in under a minute which carriers you can move to and which one the tool recommends (first-year cost). First /mobile-deals video."
utm:
  tiktok_A: utm_source=tiktok&utm_campaign=tiktok_bill-check-demo_a
  tiktok_B: utm_source=tiktok&utm_campaign=tiktok_bill-check-demo_b
  reels_A: utm_source=instagram&utm_campaign=instagram_bill-check-demo_a
  reels_B: utm_source=instagram&utm_campaign=instagram_bill-check-demo_b
utm_note: "Campaign = <platform>_<slug>_<variant>: satisfies both the creator spec (<platform>_<slug>) and the chief's brief (<slug>_<variant>). MobileComparePage reads utm_source + utm_campaign (_initParam), and ?tab=bill opens the bill tab directly."
links:
  tiktok_A: https://lucent-kulfi-f037ad.netlify.app/mobile-deals?tab=bill&utm_source=tiktok&utm_campaign=tiktok_bill-check-demo_a
  tiktok_B: https://lucent-kulfi-f037ad.netlify.app/mobile-deals?tab=bill&utm_source=tiktok&utm_campaign=tiktok_bill-check-demo_b
  reels_A: https://lucent-kulfi-f037ad.netlify.app/mobile-deals?tab=bill&utm_source=instagram&utm_campaign=instagram_bill-check-demo_a
  reels_B: https://lucent-kulfi-f037ad.netlify.app/mobile-deals?tab=bill&utm_source=instagram&utm_campaign=instagram_bill-check-demo_b
link_placement: "TikTok / Reels comment links are not tappable: bio link (TikTok) and same-day story link sticker (IG) set to that variant's URL on its posting day; end card shows the host; pinned comment keeps the full URL copyable."
data_checked_at: "2026-12-06 10:08-10:25 +02:00"
live_checks:
  - "GET https://lucent-kulfi-f037ad.netlify.app/mobile-deals?tab=bill -> HTTP 200 (2026-12-06 ~10:15)"
  - "Live bundle main-vuK0bhJr.js -> MobileComparePage-BlCp8M12.js contains 'ניתוח חשבון' and lazy-loads BillCheck-4zclHa9y.js: the bill tab is in production"
  - "POST-only endpoint /api/mobile/bill/scan answers 405 to GET on both 127.0.0.1:5000 and the ngrok edge: route registered and reachable; config has an Anthropic key and bill_scan_enabled is unset (code default true)"
  - "Privacy policy section 5א live on https://lucent-kulfi-f037ad.netlify.app/privacy: file not stored (memory only), only plan details are read, no name / ID / phone / account number, anonymous plan statistics are kept, manual entry possible"
  - "UI copy in BillCheck.jsx: 'זה לוקח בדרך כלל חצי דקה עד דקה', compares against 'כל 10 המפעילים לשנה הקרובה', has 'הזנה ידנית, בלי העלאה'"
prices_quoted: "NONE. The video quotes no price or saving of its own. Any number on screen is whatever the tool returns for the sample bill on recording day (see production rules)."
status: draft
revision: 1
revision_log: "r1 (2026-12-06, review round 1): privacy overlay, voice, caption and pinned comments now match policy 5א ('לא נשמר אצלנו', 'לא נשמרים', names Claude of Anthropic); hook line 2 'אם כדאי לעבור'; variant B first frame labelled 'תוצאה לחשבון לדוגמה'; 'פחות מדקה' -> 'תוך דקה' / 'בערך דקה'; TikTok A and B both Sat 20:30 a week apart; Reels B moved to Mon 2026-12-14 21:00 to clear the IG clash; production rules 6-7 added (timing, bill_stats recording row). No prices in this draft."
---

# Bill check demo - TikTok / Reels (A/B on the first frame)

## Hook (0:00-0:02): only the FIRST FRAME differs

Same on-screen text and same voiceover in both:
- On-screen (center, 2 lines, big): `העליתי חשבון סלולר` / `וראיתי אם כדאי לעבור`
- Spoken: "העליתי את חשבון הסלולר, ותוך דקה ראיתי אם כדאי לעבור ולאן."

**Variant A, first frame = the bill:** a phone camera over the SAMPLE bill on a table, personal fields visibly blurred, the label `חשבון לדוגמה` readable.

**Variant B, first frame = the result:** a freeze of the tool's result card for the same sample bill ("אפשר לחסוך כ-X בשנה" or "החבילה הנוכחית משתלמת", whatever the tool showed), carrier names blurred, with a readable label in the center safe zone: `תוצאה לחשבון לדוגמה`. (Variant A shows `חשבון לדוגמה`; same idea in both, so the tested variable stays bill vs result.)

## Script from 0:02 (identical in A and B)

| Time | Visual | On-screen text (center safe zone; never the bottom 20% or the right edge) | Spoken |
|---|---|---|---|
| 0:02-0:06 | Screen-record: the /mobile-deals page, tap on the "ניתוח חשבון" tab | `בדיקה בחינם, בלי הרשמה` | "נכנסים לעמוד השוואת הסלולר, לשונית ניתוח חשבון." |
| 0:06-0:10 | Pick the photo, tick the consent box (show it clearly) | `הקובץ לא נשמר אצלנו` / `שם, טלפון ות"ז לא נשמרים` | "מעלים צילום או PDF. הקובץ לא נשמר אצלנו, ושם, טלפון ותעודת זהות לא נשמרים." |
| 0:10-0:15 | The reading screen ("מה קראנו בחשבון"): price, GB, usage of the line | `קורא רק את פרטי התוכנית` / `מחיר, נפח, שימוש` | "הוא קורא רק את פרטי התוכנית: מחיר, נפח גלישה, וכמה באמת גלשתי." |
| 0:15-0:20 | Scroll the result: the "possible" list and the "recommended" card, carrier names blurred | `משווה מול 10 המפעילים` / `לפי עלות שנה ראשונה` | "ואז הוא משווה מול כל עשרת המפעילים, לפי מה שאשלם בשנה הראשונה, לא רק בחודש הראשון." |
| 0:20-0:22 | Tap "תיקון הפרטים", show the manual option | `לא רוצים להעלות?` / `אפשר להקליד ידנית` | "לא בא לכם להעלות? מקלידים את הפרטים ידנית." |
| 0:22-0:24 | End card, small centered text, mid-screen | `הקישור בביו` / `lucent-kulfi-f037ad.netlify.app/mobile-deals` | "הקישור בביו." |

(The end-card URL line is the only line with no Hebrew word: it is a bare URL on its own line, so it carries no BiDi risk; it stays small and centered.)

## Production rules (blocking)

1. **Synthetic bill only.** Build a plain one-page bill mockup: label `חשבון לדוגמה`, invented line, no carrier logo, no carrier design, no real person's details. Personal fields (name, phone, account no.) are filled with obvious dummies AND blurred. Never film a real customer bill (hooks brief, angle 1 + avoid 4) and never imitate a carrier's bill layout.
2. **No saving promise.** The voice and overlays never say a number. In variant B the first frame shows the tool's actual output for the sample bill; if the tool says "החבילה הנוכחית משתלמת", that is the frame. Do not edit the number, do not pick a mockup price designed to make a big saving (set the sample line close to a typical rate card, e.g. a 5G plan in the 40-60 ש"ח band, and keep the recorded result as is).
3. **Blur every carrier name in the result card.** The result can name any carrier, including Pelephone; the video must not present a specific carrier as the recommended switch (hooks brief avoid 2). It demonstrates the tool, not an offer.
4. Record on the live Netlify origin on the posting day (the scan runs on the live API; if it fails, do not fake the result screen, report to the chief).
5. Center safe zone for all text; end-card URL small, mid-screen, not full width.
6. Timing words: the copy says "תוך דקה" / "בערך דקה" (the UI itself says "חצי דקה עד דקה, בדרך כלל"). Do not cut the wait out of the recording to make it look faster than that.
7. Log the recording date and time on the board: the scan runs on the live API from a public IP, so it creates one anonymous `bill_stats` row counted as a real bill (`is_test` is set only for loopback / private callers). The analyst must exclude it from bill statistics.
8. Keep comments, duet and stitch ON. No paid music from a creator; pick a quiet commercial-library bed under the voice.

## Caption (same for A and B)

```
בדקנו כמה זמן לוקח לבדוק חשבון סלולר: בערך דקה.
מעלים צילום או PDF, והכלי מראה לאילו מפעילים אפשר לעבור ומה הוא ממליץ, לפי עלות שנה ראשונה.
הקובץ לא נשמר אצלנו, ושם, טלפון ות"ז לא נשמרים. אפשר גם להקליד ידנית.
בחינם, בלי הרשמה. הקישור בביו.
סלולר #חשבון_סלולר #חיסכון #השוואת_מחירים
```

(No "פרסומת" prefix: the video promotes MOCA's own free tool and names no carrier or offer. If the chief prefers to show carrier names unblurred, add `פרסומת |` at the start of line 1.)

## Pinned first comment (copyable, not tappable)

A:
```
הקישור המלא להעתקה (וגם בביו):
https://lucent-kulfi-f037ad.netlify.app/mobile-deals?tab=bill&utm_source=tiktok&utm_campaign=tiktok_bill-check-demo_a
מה קורה עם הקובץ: נשלח לקריאה אוטומטית בשירות Claude של Anthropic ולא נשמר אצלנו. נשמרים רק פרטי תוכנית אנונימיים לסטטיסטיקה, בלי שום פרט מזהה. הפירוט המלא במדיניות הפרטיות באתר.
```
B: same text, link with `utm_campaign=tiktok_bill-check-demo_b`.

## Reels cross-post

Same video and caption; caption line 4 becomes `בחינם, בלי הרשמה. הקישור בסטורי של היום.`, end card `הקישור בסטורי`. Story link sticker = `instagram_bill-check-demo_a|b` URL. Pinned comment with the instagram UTM.

## Posting suggestion

TikTok weekend-evening prior, same hour for both variants as the test_variable promises: A on Sat 2026-12-12 20:30, B on Sat 2026-12-19 20:30 (both after Shabbat, a week apart, so the only confound is the week; log it). Reels: A on Tue 2026-12-08 21:00, B on Mon 2026-12-14 21:00 (moved off Thu 12-10, which is the `esim-precheck-carousel` A evening: one IG feed post per evening; both 21:00, inside the Sun-Thu hero window). If last week's `hanukkah-europe-week` pair gets approved for the same weekend, the chief should move one pair a week, never two TikToks on the same evening.

## Why this should work

- Performance insights: the bill tab already draws the most clicks among /mobile-deals visitors (8 tab picks this week) but 0 scans, and /mobile-deals went public with zero distribution. A demo shows what happens after the tap.
- Hooks brief #1 (NEW) with its exact A/B variable (first frame: blurred bill vs result), and SEO report 2026-12-06 social angle 2 ("the most viral and unique angle we have").
- Lessons (high confidence): links only to the Netlify host, utm_source/utm_campaign, text in the center safe zone. Lesson (low, n=2): a bio link alone barely converted, so the pinned comment and story sticker carry the full URL too.
- The privacy lines repeat the live policy (section 5א) word for word in meaning, and the copy promises no saving, so the claim is only what the tool itself does.
