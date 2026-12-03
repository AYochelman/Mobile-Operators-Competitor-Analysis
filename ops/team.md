# MOCA agent team - roster, rhythm, sources

## Roster
| Agent | File | Pattern role | Writes |
|---|---|---|---|
| chief (skill, main session) | `.claude/skills/chief/SKILL.md` | orchestrator | board, reports, published.json |
| provider-mail | `.claude/agents/provider-mail.md` | worker | providers/mail-*.md, Gmail drafts |
| trend-scout | `.claude/agents/trend-scout.md` | worker (research) | handoffs/hooks-brief.md |
| content-creator | `.claude/agents/content-creator.md` | optimizer | content/drafts/* |
| content-reviewer | `.claude/agents/content-reviewer.md` | evaluator | content/reviews/* |
| content-analyst | `.claude/agents/content-analyst.md` | worker (feedback loop) | handoffs/performance-insights.md, memory/lessons.md |
| finance-controller | `.claude/agents/finance-controller.md` | worker | finance/report-*.md |
| ops-guardian | `.claude/agents/ops-guardian.md` | worker (read-only) | reports/health-*.md |
| seo-growth | `.claude/agents/seo-growth.md` | worker (read-only) | reports/seo-*.md |
| b2b-sales | `.claude/agents/b2b-sales.md` | worker | sales/*, Gmail drafts |
| provider-onboarding | `.claude/agents/provider-onboarding.md` | worker (plans only) | providers/onboarding-*.md |

## Rhythm (scheduled 2026-12-03 as local tasks moca-team-daily / -weekly-content / -weekly-sales / -monthly-finance)
- Daily 08:45 (after the 08:20 morning digest): `/chief דוח יומי` = provider-mail + ops-guardian.
- Sunday 10:00: `/chief סבב שבועי` = analyst + scout + seo-growth -> creator -> reviewer.
- Monday 10:00: `/chief מכירות` = b2b-sales.
- On demand: provider-onboarding, triggered by the mail digest.
- 1st of month 10:00: `/chief כסף` = finance-controller.

## Loop
scout (what works out there) + analyst (what worked for us) -> creator -> reviewer -> Alon
approves and publishes -> chief logs to published.json -> analyst measures -> lessons.md.

## Sources the design drew on
- Anthropic, Building effective agents (orchestrator-workers, evaluator-optimizer): https://www.anthropic.com/research/building-effective-agents
- Anthropic, How and when to use subagents in Claude Code: https://claude.com/blog/how-and-when-to-use-subagents-in-claude-code
- Subagents return through the orchestrator, no peer chat: https://www.lowcode.agency/blog/claude-code-subagents-guide
- Narrow workers, broad orchestrator: https://dev.to/claudeguide/claude-multi-agent-orchestration-patterns-for-complex-workflows-2op3
- ~3 parallel subagents per turn heuristic: https://ytrofr.github.io/claude-code-guide/docs/guide/part3-extension/03-agents-and-subagents.html
- Shared memory + approval gates for irreversible actions: https://blog.hubspot.com/marketing/multi-agent-system-ai
- Human checkpoints over full autonomy: https://blogs.oracle.com/cx/toward-autonomous-marketing-coworkers
- One-hop complete briefs, shared-state write conflicts: https://dev.to/setas/i-run-a-solo-company-with-ai-agent-departments-50nf
- Quality gate with revision cap: https://searchengineland.com/self-improving-ai-content-workflows-483404
- Closed-loop audience feedback (small samples = directional): https://arxiv.org/pdf/2610.31875
