---
draft: ops/content/drafts/2026-12-13-install-at-home-japan.md
reviewer: content-reviewer
reviewed_at: 2026-12-13 21:40-21:55 +02:00 (round 1, unattended run)
verdict: FIX
total: 10/12
---

# Review: install-at-home-japan (Instagram carousel, A/B on slide 1)

## Fact check (re-run 2026-12-13 ~21:45, GET http://localhost:5000/api/esim/compare?destination=יפן, updated_at 2026-12-13T17:11:39, fx usd 3.324; read-only data/plans.db)

| Claim | Live | Result |
|---|---|---|
| "בדף יש 5GB לחודש שלם ב-8.98 ש"ח" | terminalesim `יפן – 5GB – 30 ימים` 8.98 (2.70 USD; page math 8.97), in the feed; also the DB minimum for Japan with >= 7 days and >= 5GB | TRUE as data. **Not findable on landing:** the page opens on the "שבוע" chip (`useState(7)`, band 7-13 days), which hides 30-day plans. Under "שבוע" the list starts with terminalesim `3GB ליום` (₪8 a DAY), then `5GB ליום` ₪12, then bytesim 3GB/7d ₪16. The 8.98 row appears only after tapping "חודש", where it is second (`₪9`) after the daily row. A reader who follows "טסים ליפן בחופש?" with the default chips won't see the promised price, and may take the ₪8 per-day row for it. |
| Steps (install on home Wi-Fi a day or two before, name the line, switch on at landing, data roaming off on the Israeli line, WhatsApp keeps the same number) | Hooks brief #1 sources (Cellesim, TheMarker) + the page's own help copy; roaming wording is hedged ("אם הספק מבקש"); validity small print is present | TRUE / properly hedged. |

The link returns HTTP 200 on the live Netlify origin, dest=יפן preselects and utm is read. The per-provider cap hides nothing relevant (DB minimum = feed row).

Compliance: BiDi lint passes on all slides and the caption. No em-dash, no mocaintel.com, no src=esim. `פרסומת |` opens the caption, and the affiliate disclosure is there. No phone-maker screenshots, no logos, no Pelephone-group brand. Gender-neutral (מתקינים, נחתתם, טסים). No Hanukkah wording ("בחופש" is fine).

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 1 | The price is real, but a user who clicks can't find it without a chip the copy doesn't mention. |
| 2 | Compliance | 2 | Lint, UTM, host, פרסומת, disclosure, hedged how-to. |
| 3 | Hook | 2 | Hooks brief #1 (NEW) with its own variable (instruction vs fear); utility/save format. |
| 4 | Clarity | 2 | One step per slide, short lines, one CTA. |
| 5 | Platform fit | 2 | 1080x1350, text in the central 3:4 crop, bio link + story sticker (IG comment links aren't tappable), Tue/Thu 20:30. |
| 6 | Test design | 1 | Exactly one variable (slide 1), but on Tue vs Thu; no metric named. |

**Total 10.** Verdict FIX because of fix 1 only (a two-word change); everything else may ship as is.

## Fix list

1. **Line 67 (slide 6) and line 81 (caption), blocking.** Tell the reader which chip to tap, and use the number the page shows. Slide 6 line 2: `בדף יש 5GB לחודש שלם בכ-9 ש"ח (בוחרים "חודש")`. Caption line 81: `טסים ליפן? בדף יש היום 5GB לחודש שלם בכ-9 ש"ח, בבחירת "חודש" (נבדק ב-13.12.2026).` Why: the page opens on "שבוע", which hides 30-day plans; the row is shown as `₪9`, and the first row under "חודש" is a ₪8 PER-DAY plan, so the reader needs the chip and the "חודש שלם" wording to land on the right row. Both lines still open with a Hebrew word.
2. **Line 40 (slide 2), non-blocking.** `סורקים את ה-QR מהמייל` misses providers that install through their app. Suggested: `סורקים את ה-QR מהמייל (או מתקינים מהאפליקציה של הספק), יום-יומיים לפני הטיסה.` If it gets too long for the slide, put the parenthesis in the small print.
3. **Line 83 (hashtag line, cosmetic).** `טיסה #eSIM ...` opens with a bare word only to pass BiDi. `טיפים לטיסה: #eSIM #טיפים_לטיסה #יפן` reads more naturally and still opens with Hebrew.
4. **Line 88, test metric (non-blocking).** Name it: saves per reach (IG Insights) as the primary metric for a how-to carousel, with story-sticker taps and `utm_campaign=instagram_install-at-home-japan-a|b` destination picks as secondary. Directional only (Tue vs Thu, n=1).
5. **Line 88, re-read rule, keep and extend.** On posting morning, also confirm that the 30-day row is still visible under "חודש" on the live page (open the link on a phone). The feed is capped per provider, so a new terminalesim tier could push the row out.

## Round 2 (2026-12-13 ~22:00 +02:00, draft revision 1)

Re-check: /api/esim/compare?destination=יפן is unchanged (updated_at 2026-12-13T17:11:39). terminalesim `יפן – 5GB – 30 ימים` 8.98 (page math 8.97) appears as ₪9 under the "חודש" chip, second after the ₪8-per-day row; "5GB לחודש שלם" points the reader to the right row. BiDi lint is OK on all slides and the caption. No em-dash, no Hanukkah wording, no src=esim, no mocaintel.com. Both links return HTTP 200.

| Round-1 fix | Status |
|---|---|
| 1 Slide 6 + caption: "בכ-9 ש"ח" + "בוחרים 'חודש'" / "בבחירת 'חודש'" | DONE, and true for a reader who clicks |
| 2 App-install alternative | DONE (small print on slide 2) |
| 3 Hashtag line | DONE (`טיפים לטיסה: ...`) |
| 4 Success metric | DONE (saves per reach, then sticker taps / destination picks) |
| 5 Posting-morning check that the row is visible under "חודש" | DONE |

Scores: Facts 2, Compliance 2, Hook 2, Clarity 2, Platform fit 2, Test design 1 (Tue vs Thu, metric named, directional). **Total 11 -> PASS.**
