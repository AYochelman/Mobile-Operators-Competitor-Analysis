---
draft: ops/content/drafts/2026-12-06-esim-precheck-carousel.md
reviewer: content-reviewer
reviewed_at: 2026-12-06 (round 1)
verdict: PASS
total: 10/12
---

# Review: esim-precheck-carousel (Instagram, A/B on slide 1)

## Fact check (re-run 2026-12-06, GET http://127.0.0.1:5000/api/esim/compare?destination=ארצות הברית, updated_at 2026-12-06T07:41:43, fx usd 3.284; data/plans.db global_plans read-only)

| Claim | Live row | Result |
|---|---|---|
| A week in the USA with 5GB: 16.42 | esimgenius `ארצות הברית – 5GB – 7 ימים` 16.42 (5.00 USD); next exactly-7d row bytesim 21.34 | TRUE; cheapest exactly-7-day >=5GB in the DB too. |
| A week with 10GB: 29.55 | esimgenius `ארצות הברית – 10GB – 7 ימים` 29.55 (9.00 USD); next bytesim 32.51 | TRUE; cheapest exactly-7-day >=10GB. |
| No "הכי זול" claim | terminalesim 5GB/30d 10.87 exists in the DB but not on the page | Copy avoids "cheapest", so no contradiction. |

Checks content (slides 2-4): *#06# shows the EID on eSIM-capable phones on most models, and slide 2 already hedges ("לא מופיע? בודקים בהגדרות לפני שמוותרים"); slide 3 limits the lock risk to a phone bought from a carrier abroad (correct for Israel, where carrier locking of locally sold phones is not the norm); slide 4 asks a question and states no rule. Matches the TheMarker guide cited in the brief.

Link: `https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=<ארצות הברית encoded>&utm_source=instagram&utm_campaign=instagram_esim-precheck_a|b`, HTTP 200 today. No mocaintel.com, no src=esim.
BiDi lint on all 6 slides, both slide-1 variants and the caption: OK ("חייגו *#06#" opens with a Hebrew word; hashtag line opens with "טיסה"). No em-dash. "פרסומת |" opens the caption, affiliate disclosure present. Gender-neutral plural throughout. No provider or carrier logos, no Pelephone brand.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 2 | Both prices match the page and the DB under the exactly-7-day rule; the how-to claims are hedged. |
| 2 | Compliance | 2 | Lint, UTM, host, פרסומת, affiliate disclosure, no logos. |
| 3 | Hook | 1 | Brief #5 (NEW, utility) adapted from a 12s video to a carousel; directional evidence only, no MOCA result yet. |
| 4 | Clarity | 2 | One idea per slide, one CTA (bio link + save). |
| 5 | Platform fit | 2 | 1080x1350, 6 slides, saveable checklist, bio link + story sticker. |
| 6 | Test design | 1 | Only slide 1 differs (instruction vs question), good. But A Thu vs B Sun adds a day confound, and Thu 12-10 collides with another IG post (fix 1). |

**Total 10 -> PASS.** Fix 1 is a scheduling item for the chief before booking; fixes 2-3 optional.

## Fix list

1. **Line 107, schedule (required before booking).** Variant A (Thu 12-10 20:30) is 30 minutes before `bill-check-demo` Reels B (Thu 12-10 21:00) on the same IG account. Chief: one IG feed post per evening. The bill-check review proposes moving that Reel to Mon 12-14 21:00; if instead this carousel moves, keep A and B on the same weekday a week apart (e.g. Thu 12-10 and Thu 12-17, 20:30) to remove the day confound.
2. Optional, line 94: `ובסוף משווים: חבילת 7 ימים בארה"ב עם 5GB מתחילה היום ב-16.42 ש"ח (נבדק ב-6.12.2026).` Other 7-day 5GB packages cost more (bytesim 21.34), so "עולה" could read as the price of any such package; "מתחילה ב" is true under the exactly-7-day rule (verified in the DB).
3. Optional, front matter `factual_basis_for_checks` says the wording is hedged with "ברוב הטלפונים", but slide 2 does not contain it. Either drop that phrase from the front matter or change line 54 to `מופיע מספר EID? הטלפון תומך ב-eSIM.` Not blocking: line 55 already covers phones that show nothing.
4. Re-read both USA prices the morning of each post (line 107 already says so).
