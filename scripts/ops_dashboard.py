"""Build the MOCA agent-team dashboard: ops/reports/dashboard.html.

Reads only local files (agent definitions, ops/ outputs, scheduled-task
definitions) and writes one self-contained HTML page. The page lives under
ops/reports/ because it quotes provider mail and money items, which are
gitignored.

    python scripts/ops_dashboard.py            # build
    python scripts/ops_dashboard.py --open     # build and open in the browser

The chief skill runs it at the end of every team run.
"""
import json
import re
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPS = ROOT / "ops"
AGENTS_DIR = ROOT / ".claude" / "agents"
TASKS_DIR = Path.home() / ".claude" / "scheduled-tasks"
TEMPLATE = OPS / "dashboard_template.html"
OUT = OPS / "reports" / "dashboard.html"

# agent -> (output glob relative to ops/, expected cadence in hours or None)
OUTPUTS = {
    "provider-mail": ("providers/mail-*.md", 30),
    "ops-guardian": ("reports/health-*.md", 30),
    "trend-scout": ("handoffs/hooks-brief.md", 8 * 24),
    "content-analyst": ("handoffs/performance-insights.md", 8 * 24),
    "seo-growth": ("reports/seo-*.md", 8 * 24),
    "content-creator": ("content/drafts/*.md", 8 * 24),
    "content-reviewer": ("content/reviews/*.md", 8 * 24),
    "b2b-sales": ("sales/weekly-*.md", 8 * 24),
    "finance-controller": ("finance/report-*.md", 32 * 24),
    "provider-onboarding": ("providers/onboarding-*.md", None),
}
PLACEHOLDER = "Not generated yet"


def _read(p):
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip('"')
    return out


def _excerpt(text, limit=600):
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S).strip()
    return body[:limit] + ("..." if len(body) > limit else "")


def _iso(ts):
    return datetime.fromtimestamp(ts).isoformat(timespec="minutes")


def agents():
    now = datetime.now().timestamp()
    rows = []
    for f in sorted(AGENTS_DIR.glob("*.md")):
        fm = _frontmatter(_read(f))
        name = fm.get("name", f.stem)
        pattern, cadence = OUTPUTS.get(name, (None, None))
        files = [p for p in OPS.glob(pattern) if p.name != ".gitkeep"] if pattern else []
        files = [p for p in files if PLACEHOLDER not in _read(p)[:300]]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        latest = files[0] if files else None
        status = "never"
        if latest:
            age_h = (now - latest.stat().st_mtime) / 3600
            status = "ok" if cadence is None or age_h <= cadence else "late"
        rows.append({
            "name": name,
            "description": fm.get("description", ""),
            "model": fm.get("model", "inherit"),
            "outputs": len(files),
            "status": status,
            "last_run": _iso(latest.stat().st_mtime) if latest else None,
            "last_file": str(latest.relative_to(ROOT)).replace("\\", "/") if latest else None,
            "excerpt": _excerpt(_read(latest)) if latest else "",
        })
    return rows


def board():
    rows = []
    for line in _read(OPS / "board.md").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and cells[0].isdigit():
            rows.append(dict(zip(["id", "task", "owner", "status", "due", "notes"], cells[:6])))
    return rows


def drafts():
    out = []
    for p in sorted((OPS / "content" / "drafts").glob("*.md"), reverse=True):
        fm = _frontmatter(_read(p))
        review = OPS / "content" / "reviews" / p.name
        verdict = None
        if review.exists():
            text = _read(review)
            # the latest review round wins; prefer explicit "Verdict:" lines
            found = re.findall(r"(?i:verdict):?\**\s*(PASS|FIX|REJECT)\b", text) or \
                re.findall(r"\b(PASS|FIX|REJECT)\b", text)[:1]
            verdict = found[-1] if found else None
        out.append({
            "file": p.name,
            "platform": fm.get("platform", ""),
            "format": fm.get("format", ""),
            "hook": fm.get("hook pattern used", fm.get("hook", "")),
            "status": fm.get("status", "draft"),
            "verdict": verdict,
        })
    return out


def needs_alon():
    reports = sorted((OPS / "reports").glob("*-20*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in reports:
        text = _read(p)
        m = re.search("דורש אותך(.*?)(?:\n#+ |\n\\*\\*\\d|\\Z)", text, re.S)
        if m:
            items = [l.strip(" -*0123456789.") for l in m.group(1).splitlines() if l.strip().startswith(("-", "*", "1", "2", "3", "4", "5"))]
            return {"source": p.name, "items": [i for i in items if i][:12]}
    return {"source": None, "items": []}


def schedules():
    out = []
    for d in sorted(TASKS_DIR.glob("moca-team-*")):
        fm = _frontmatter(_read(d / "SKILL.md"))
        out.append({"id": d.name, "title": fm.get("title", d.name), "description": fm.get("description", "")})
    return out


def reports():
    files = sorted((OPS / "reports").glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:12]
    return [{"file": p.name, "when": _iso(p.stat().st_mtime)} for p in files]


def lessons():
    text = _read(OPS / "memory" / "lessons.md")
    return [l[2:].strip() for l in text.splitlines() if l.startswith("- ")][:10]


def build():
    data = {
        "generated_at": datetime.now().isoformat(timespec="minutes"),
        "agents": agents(),
        "board": board(),
        "drafts": drafts(),
        "needs_alon": needs_alon(),
        "schedules": schedules(),
        "reports": reports(),
        "lessons": lessons(),
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = _read(TEMPLATE).replace("/*__DATA__*/null", payload)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    path = build()
    print(path)
    if "--open" in sys.argv:
        webbrowser.open(path.as_uri())
