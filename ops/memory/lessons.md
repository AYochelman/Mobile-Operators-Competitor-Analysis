# Proven content lessons

Writer: content-analyst (append-only, newest first). Each lesson: date, claim, evidence
(numbers + sample size), confidence (low / medium / high). A lesson with fewer than 3
posts behind it is "low" and must say so. Creator and scout read this before every run.

## 2026-12-03 (content-analyst, first baseline run)
- Links to `esim.mocaintel.com` are dead (HTTP 525 on 2026-12-03, mocaintel takedown since 2026-07-13); all 15 ledger links used that host. Live page: `https://lucent-kulfi-f037ad.netlify.app/esim-deals` (HTTP 200). Evidence: curl check this run. Confidence: high (observed).
- A TikTok link in the bio alone produced no measurable visits: 2 Postiz posts, 825 views, 0 sessions tagged dontland / compare30s. Evidence: Postiz post analytics + esim_events. Confidence: low (n=2 posts).
- Paid TikTok traffic did not convert: tiktok_launch 1,055 sessions -> 5 destination picks (0.5%) -> 1 affiliate click-out (0.09%), sessions flat across all hours of the day. Evidence: esim_events + affiliate_clicks (is_bot=0), 2026-06-29 to 07-02. Confidence: medium (one campaign, large session count).
- Facebook-referred visitors engaged far more than paid TikTok ones: ~23 sessions, 8 destination picks (~35%), still 0 click-outs. Evidence: esim_events, July 2026, about 5 tagged FB posts. Confidence: low.
- Pain hook vs curiosity hook on TikTok: 419 vs 406 views, 5 vs 2 likes. No conclusion (n=1 each; comments were off on the curiosity post). Confidence: low.
- The "non-bot" seo_dest affiliate clicks (36, on 07-11/07-12, 36 IPs, no country, alongside 1,296 flagged bots) look like undetected crawlers, and the src=esim/no-campaign clicks come from 4-8 internal IPs: do not count either as user demand. Evidence: affiliate_clicks pattern. Confidence: medium.

## Known from before the team existed (from memory / past posts)
- 2026-07: Hebrew lines that open with a Latin word or hashtag render scrambled on FB/IG (high, observed).
- 2026-07: TikTok text outside the center safe zone gets covered by the UI (high, observed).
- 2026-07: `src=esim` links earned zero attribution; only utm_source/utm_campaign is tracked (high, observed).
