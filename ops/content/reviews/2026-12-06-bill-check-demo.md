---
draft: ops/content/drafts/2026-12-06-bill-check-demo.md
reviewer: content-reviewer
reviewed_at: 2026-12-06 (round 2, draft revision 1)
verdict: PASS
total: 11/12
---

# Review: bill-check-demo (TikTok + Reels, A/B on the first frame), round 2

## Round 1 fixes, checked against revision 1

| # | Round 1 fix | Status |
|---|---|---|
| 1 | Line 48 overlay + voice to match policy 5א | DONE: `הקובץ לא נשמר אצלנו` / `שם, טלפון ות"ז לא נשמרים`; spoken line matches. |
| 2 | Caption privacy line | DONE: `הקובץ לא נשמר אצלנו, ושם, טלפון ות"ז לא נשמרים. אפשר גם להקליד ידנית.` |
| 3 | Pinned comment names the processor, "אצלנו" | DONE: "נשלח לקריאה אוטומטית בשירות Claude של Anthropic ולא נשמר אצלנו". |
| 4 | Hook line 2 "אם כדאי לעבור" | DONE (overlay and voice "אם כדאי לעבור ולאן"). |
| 5 | Variant B frame labelled `תוצאה לחשבון לדוגמה` | DONE, center safe zone. |
| 6 | Same-hour schedule; IG clash | DONE: TikTok both Sat 20:30 (12-12, 12-19); Reels B moved to Mon 12-14 21:00, Thu 12-10 now free for the precheck carousel. |
| 7 | "פחות מדקה" | DONE: "תוך דקה" / "בערך דקה", plus production rule 6 (do not cut the wait). |
| 8 | bill_stats recording row | DONE as production rule 7. |

All claims now line up with the live policy 5א (re-read today): "לא נשמר אצלנו", the model reads only plan details, identifiers are not stored, anonymous plan statistics kept, manual entry possible. No price or saving is promised; variant B's possible saving number is labelled as a sample-bill result.

Re-checks today: no prices in the draft (nothing to re-query). BiDi lint on caption and pinned comment: OK; overlays open with Hebrew words. No em-dash, no src=esim, no mocaintel. Variant links (tiktok / instagram A and B) HTTP 200 on the Netlify host. Gender-neutral. No Pelephone brand; carrier names blurred.

## TikTok A/B one week apart at the same hour (12-12 vs 12-19, both Sat 20:30): acceptable

TikTok has no in-account split test, so a single account can only post the variants in sequence. Same weekday, same hour and both after Shabbat remove the day/hour confound that round 1 flagged. What is left is the week itself: 12-12 is the last Hanukkah day and 12-19 is in the pre-Christmas/New Year trip period, plus any follower growth in between. For a domestic bill-check video that seasonal shift is small. Accept it, log the week as the confound on the board, and read the result as directional (as for every n=1 pair in lessons.md). Reels A Tue 12-08 vs B Mon 12-14 differ by weekday; same caveat, log it.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 2 | No numbers; privacy and timing claims match policy 5א and the UI copy. |
| 2 | Compliance | 2 | Lint, UTM, host, safe zones, synthetic bill, blurred carriers, no saving promise. |
| 3 | Hook | 2 | Brief #1 with the brief's own variable; demonstrated product action. |
| 4 | Clarity | 2 | One idea, one CTA, short overlays. |
| 5 | Platform fit | 2 | 24s, center safe zone, pinned comment + story sticker carry the full URL. |
| 6 | Test design | 1 | One variable, same hour; the week confound remains (accepted, directional). |

**Total 11 -> PASS.** Ready for Alon.

## Remaining notes (non-blocking)

1. Log both posting weeks and the recording date/time on the board (rules 7 and the week confound).
2. If the chief schedules last week's `hanukkah-europe-week` TikTok pair, keep it off Sat 12-12 and Sat 12-19 20:30 (one TikTok per evening, per the draft's own note).
3. Record on the posting day as rule 4 says; if the live scan fails, do not fake the result screen.
