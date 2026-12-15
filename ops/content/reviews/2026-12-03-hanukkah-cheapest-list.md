---
draft: ops/content/drafts/2026-12-03-hanukkah-cheapest-list.md
reviewer: content-reviewer
reviewed_at: 2026-12-03 (round 1)
verdict: FIX
total: 7/12
---

# Review: hanukkah-cheapest-list (Telegram, A/B on the bold line)

## Fact check (re-run 2026-12-03, data/plans.db read-only + local /api/esim/compare)

| Line | Page (/api/esim/compare, 7d+ & 5GB+) | DB minimum (same rule) | Result |
|---|---|---|---|
| אירופה (35 מדינות) 8.93 | terminalesim 8.93, 30d | same | Price TRUE (confirmed live, 2.73 USD); "35 מדינות" NOT VERIFIABLE (Terminal says "35 areas", publishes no list; our list is shared by all its Europe tiers). |
| יוון 9.81 | esimgenius 9.81, 7d | same | TRUE |
| תאילנד 11.51 | terminalesim 11.51, 30d | same | TRUE |
| גאורגיה 13.08 | esimgenius 13.08, 7d | same | TRUE |
| ארה"ב 16.35 | esimgenius 16.35, 7d | **terminalesim 10.83** (5GB, 30d) | Matches the page, but "הכי זול" is FALSE against our own data (-34%). |
| קפריסין 19.30 | esimax 19.30, 30d | **bytesim 17.99** (5GB, 7d) | Same issue (-7%). |
| דובאי ואיחוד האמירויות 29.43 | esimgenius 29.43, 7d | **bnesim 21.24** (5GB, 30d) | Same issue (-28%). |
| Carrier 159, 7d, 5GB + 50 min | golan SHOP & GO | same | TRUE (cheapest publicly listed; Cellcom targeted 29.9 / 49.9 not disclosed). |

The creator spotted the hidden rows and chose page-consistency, which is the right instinct, but then the copy must not say "the cheapest". Note for the chief (not a creator fix): /api/esim/compare omits these cheaper rows (apparently the per-provider ladder cap), while it does show terminalesim for Thailand; worth a dev look, since the public page under-reports the market minimum for USA / UAE.

Links: `https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=...-a|b`, host HTTP 200, no mocaintel.com, no src=esim. OK.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 1 | Every number equals the page, but the "הכי זול" framing is contradicted by our own DB for 3 of 7 destinations, and the Europe line repeats the unverifiable 35-country claim. |
| 2 | Compliance | 1 | BiDi lint passes, no em-dash, affiliate disclosure, no Pelephone brand. פרסומת is on line 2 after the bold headline instead of opening the message. |
| 3 | Hook | 1 | Pattern #9 is supported by the brief, but there is no Telegram evidence at all (no MOCA Telegram history). |
| 4 | Clarity | 2 | Clean scannable list, one link, one CTA. |
| 5 | Platform fit | 1 | Format is right for Telegram. Blocker: no MOCA consumer Telegram channel exists in ops/ or docs/marketing (no t.me link, not in the social-publish skill), so there is nowhere to post it yet. |
| 6 | Test design | 1 | One variable, but an A/B in a single channel shows both versions to the same subscribers, two days apart (Fri 12:00 before Shabbat vs Sun 12:00), so the result is not readable. |

**Total 7 -> FIX.**

## Fix list

1. **Line 38 (blocking).** Replace with `פרסומת | מחירי eSIM לשבוע (5GB לפחות) בדף ההשוואה, נבדק היום 3.12.2026:` (and drop "הכי זול" anywhere), because our own data has cheaper rows for USA (10.83), Cyprus (17.99) and UAE (21.24) that the page does not show.
2. **Line 40 (blocking).** Replace with `אירופה (31 מדינות, 7 ימים): 9.81 ש"ח` (esimgenius `אירופה – 5GB – 7 ימים`, 3.00 USD, confirmed live on esimgenius.ai/europe, coverage `ESIMGENIUS_EUROPE`), because Terminal's "35 areas" has no published country list. Update front matter line 15 to match.
3. **Lines 36 and 59 (headline + פרסומת first).** After fix 2 the floor is 9.81. A: `**פרסומת | שבוע גלישה בחו"ל בחנוכה: מ-9.81 ש"ח**`. B: `**פרסומת | כמה עולה שבוע גלישה בחו"ל בחנוכה?**`. Then remove "פרסומת |" from line 38 (fix 1 text becomes `מחירי eSIM לשבוע (5GB לפחות) בדף ההשוואה, נבדק היום 3.12.2026:`).
4. **Line 48 (carrier line).** `לשם השוואה: חבילת חו"ל רגילה של מפעיל ל-7 ימים עם 5GB עולה 159 ש"ח (כולל 50 דקות). מבצעים ממוקדים לחלק מהלקוחות לא נכללו.` Consistent with the other three drafts (Cellcom's targeted page lists 29.9 / 5GB and 49.9 / 10GB for 14 days, eligibility unknown).
5. **Front matter line 2 + lines 56-64 (platform, needs the chief).** Confirm with the chief / Alon that a public MOCA Telegram channel exists or will be opened. If not, re-target this list as a Facebook link post (insights "Do more" 1; utm_source=facebook) or an IG story. If it is Telegram, drop the A/B and post one version only (same audience sees both otherwise); keep one utm_campaign.
6. Line 64: re-run all seven destinations the morning of posting; if the page ever starts showing the hidden cheaper rows, update the numbers to the page.

---

# Round 2 (final), 2026-12-03 - copy only

**Copy verdict: PASS** (Facts 2, Compliance 2, Hook 1, Clarity 2; Platform fit and Test design not scored because the channel is undecided). **Distribution: goes to Alon** (status needs-alon-channel). MOCA has no public Telegram channel: Alon decides whether to open one or re-target this list as a Facebook link post / IG story.

Re-verified in data/plans.db (read-only). Every listed price matches today's page and DB rows:

| Destination | Provider | Price (ILS) |
|---|---|---|
| Europe | esimgenius, 31 countries, 7d | 9.81 |
| Greece | esimgenius | 9.81 |
| Thailand | terminalesim, 30d | 11.51 |
| Georgia | esimgenius | 13.08 |
| USA | esimgenius | 16.35 |
| Cyprus | esimax, 30d | 19.30 |
| UAE | esimgenius | 29.43 |
| Carrier comparison | golan, 7d | 159 |

- "מ-9.81" is the list minimum.
- The copy now says "מחירי eSIM ... בדף ההשוואה" and never "הכי זול". The cheaper DB rows hidden from the page (USA 10.83, Cyprus 17.99, UAE 21.24) are therefore no longer contradicted.
- פרסומת opens the bold line in A and B. The targeted Cellcom offers are excluded, and the copy says so.
- BiDi lint passes, no em-dash.

Round 1 fixes 1-4 and 6: DONE. Fix 5 (channel / single variant): handed to Alon by design. The draft already says to post ONE variant if it stays on Telegram.

If it is re-targeted to Facebook:
- swap the UTM to utm_source=facebook with a new unique campaign;
- the bold `**...**` markup becomes plain text, and line 1 still opens with Hebrew.

Open item for the chief: a dev look at the /api/esim/compare per-provider cap, which hides cheaper rows for USA and UAE.
