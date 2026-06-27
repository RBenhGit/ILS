#!/usr/bin/env python3
import os
import sys
import re
import json
import urllib.request
import urllib.error
from datetime import datetime

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(WORKSPACE_DIR, "raw")
WIKI_DIR = os.path.join(WORKSPACE_DIR, "wiki")
TOPICS_DIR = os.path.join(WIKI_DIR, "topics")
INDEX_PATH = os.path.join(WIKI_DIR, "index.md")
LOG_PATH = os.path.join(WIKI_DIR, "log.md")
TOPICS_DIR_URL = TOPICS_DIR.replace("\\", "/")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(WIKI_DIR, exist_ok=True)
os.makedirs(TOPICS_DIR, exist_ok=True)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")


def call_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        return ""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json" if "JSON" in prompt else "text/plain",
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as response:
            res_json = json.loads(response.read().decode("utf-8"))
            return res_json["candidates"][0]["content"]["parts"][0]["text"]
    except urllib.error.HTTPError as e:
        print(f"Gemini API Error (HTTP {e.code}): {e.reason}", file=sys.stderr)
        return ""
    except Exception as e:
        print(f"Unexpected API error: {e}", file=sys.stderr)
        return ""


# ── Lint ──────────────────────────────────────────────────────────────────────

def run_lint():
    print("Running Wiki Lint Health Check...")
    topic_files = [f for f in os.listdir(TOPICS_DIR) if f.endswith(".md")]
    topic_slugs = {f[:-3] for f in topic_files}

    broken_links, orphan_pages, uncited_facts, stale_stubs, missing_summaries, index_drift = [], set(topic_slugs), [], [], [], []

    for t_file in topic_files:
        slug = t_file[:-3]
        with open(os.path.join(TOPICS_DIR, t_file), encoding="utf-8") as f:
            content = f.read()

        for link in re.findall(r'\[\[([a-zA-Z0-9\-_]+)\]\]', content):
            if link not in topic_slugs:
                broken_links.append((slug, link))
            if link in orphan_pages and link != slug:
                orphan_pages.remove(link)

        status_m = re.search(r'\*\*Status:\*\*\s*(stub|developing|mature)', content, re.I)
        date_m = re.search(r'\*\*Last updated:\*\*\s*(\d{4}-\d{2}-\d{2})', content)
        if status_m and status_m.group(1).lower() == "stub" and date_m:
            try:
                days = (datetime.now() - datetime.strptime(date_m.group(1), "%Y-%m-%d")).days
                if days > 60:
                    stale_stubs.append((slug, date_m.group(1), days))
            except ValueError:
                pass

        summ_m = re.search(r'## Summary\s*\n+([^#\n][^\n]*)', content)
        if not summ_m or len(summ_m.group(1).split()) < 15:
            missing_summaries.append(slug)

        facts_m = re.search(r'## Key Facts / Claims\s*\n+((?:-\s*[^\n]+\n*)+)', content)
        if facts_m:
            for b in re.findall(r'-\s*([^\n]+)', facts_m.group(1)):
                if not re.search(r'\[[a-zA-Z0-9\-_]+\]', b):
                    uncited_facts.append((slug, b))

    indexed_pages = set()
    if os.path.exists(INDEX_PATH):
        with open(INDEX_PATH, encoding="utf-8") as f:
            indexed_pages = set(re.findall(r'topics/([a-zA-Z0-9\-_]+)\.md', f.read()))
    for slug in topic_slugs:
        if slug not in indexed_pages:
            index_drift.append(f"Page '{slug}.md' exists in topics/ but missing from index.md")
    for slug in indexed_pages:
        if slug not in topic_slugs:
            index_drift.append(f"Page '{slug}' in index.md but file topics/{slug}.md missing")

    report = [f"# Lint Report — {datetime.now().strftime('%Y-%m-%d')}\n"]
    for title, items, fmt in [
        (f"Broken Links ({len(broken_links)})", broken_links, lambda x: f"- `[[{x[1]}]]` in {x[0]}.md"),
        (f"Orphan Pages ({len(orphan_pages)})", sorted(orphan_pages), lambda x: f"- {x}.md"),
        (f"Stale Stubs ({len(stale_stubs)})", stale_stubs, lambda x: f"- {x[0]}.md — stub since {x[1]} ({x[2]} days)"),
    ]:
        report.append(f"### {title}")
        report.extend([fmt(i) for i in items] or ["- None found."])
        report.append("")

    other = len(uncited_facts) + len(missing_summaries) + len(index_drift)
    report.append(f"### Consistency & Schema ({other})")
    for label, items in [("Index drift", index_drift), ("Short summaries", missing_summaries), ("Uncited facts", uncited_facts)]:
        if items:
            report.append(f"**{label}:**")
            report.extend([f"- {i}" if isinstance(i, str) else f"- {i[0]}.md: \"{i[1][:60]}...\"" for i in items])
    if not other:
        report.append("- All clear.")

    report_text = "\n".join(report)
    print(report_text)
    sp = os.environ.get("GITHUB_STEP_SUMMARY")
    if sp:
        open(sp, "w", encoding="utf-8").write(report_text)
    return len(broken_links) == 0 and len(index_drift) == 0


# ── Ingest ────────────────────────────────────────────────────────────────────

def run_ingest():
    print("Running Source Ingestion...")
    processed = set()
    if os.path.exists(LOG_PATH):
        processed = set(re.findall(r'\[([a-zA-Z0-9\-_]+)\]', open(LOG_PATH, encoding="utf-8").read()))

    new_sources = []
    for fn in [f for f in os.listdir(RAW_DIR) if f != ".gitkeep"]:
        slug = re.sub(r'[^a-zA-Z0-9\-]', '-', fn.lower().split('.')[0])
        if slug not in processed:
            new_sources.append((fn, slug))

    if not new_sources:
        print("Nothing new to ingest.")
        sp = os.environ.get("GITHUB_STEP_SUMMARY")
        if sp:
            open(sp, "w", encoding="utf-8").write("### Ingest\n- Nothing new to ingest.")
        return True

    pages_created, pages_updated = [], []

    for fn, source_slug in new_sources:
        content = open(os.path.join(RAW_DIR, fn), encoding="utf-8", errors="ignore").read()
        if GEMINI_API_KEY:
            prompt = f"""You are a compiler for the LLM Wiki pattern. Source slug: [{source_slug}].
Output JSON only:
{{"pages": {{"slug": "markdown content..."}}}}

Template per page:
# Title
**Type:** Topic|Entity|Synthesis
**Status:** stub|developing|mature
**Last updated:** {datetime.now().strftime('%Y-%m-%d')}
**Sources:** [{source_slug}]
## Summary
## Key Facts / Claims
(every bullet cites [{source_slug}])
## Connections
## Open Questions
## Raw Notes

Source:
{content}"""
            res = call_gemini(prompt)
            try:
                clean = res.split("```json")[1].split("```")[0] if "```json" in res else res
                for slug, md in json.loads(clean.strip()).get("pages", {}).items():
                    path = os.path.join(TOPICS_DIR, f"{slug}.md")
                    (pages_updated if os.path.exists(path) else pages_created).append(slug)
                    open(path, "w", encoding="utf-8").write(md)
            except Exception:
                c, u = _mock_ingest(source_slug, fn, content)
                pages_created.extend(c); pages_updated.extend(u)
        else:
            c, u = _mock_ingest(source_slug, fn, content)
            pages_created.extend(c); pages_updated.extend(u)

    _update_index(pages_created, pages_updated)
    _append_log(new_sources, pages_created, pages_updated)
    print(f"Ingested {len(new_sources)} source(s). Created: {pages_created}. Updated: {pages_updated}.")
    return True


def _mock_ingest(source_slug, filename, content):
    sentences = [l.strip() for l in content.split("\n") if len(l.strip()) > 30][:5]
    path = os.path.join(TOPICS_DIR, f"{source_slug}.md")
    md = f"# {source_slug.replace('-', ' ').title()}\n\n**Type:** Topic\n**Status:** stub\n**Last updated:** {datetime.now().strftime('%Y-%m-%d')}\n**Sources:** [{source_slug}]\n\n## Summary\nAutomatically compiled stub from `{filename}`.\n\n## Key Facts / Claims\n"
    for s in sentences:
        md += f"- {s.strip()} [{source_slug}]\n"
    md += "\n## Connections\n\n## Open Questions\n\n## Raw Notes\n"
    existed = os.path.exists(path)
    open(path, "w", encoding="utf-8").write(md)
    return ([], [source_slug]) if existed else ([source_slug], [])


def _update_index(created, updated):
    topic_files = sorted(f for f in os.listdir(TOPICS_DIR) if f.endswith(".md"))
    rows = []
    for t_file in topic_files:
        slug = t_file[:-3]
        content = open(os.path.join(TOPICS_DIR, t_file), encoding="utf-8").read()
        type_ = (re.search(r'\*\*Type:\*\*\s*(\w+)', content) or type('', (), {'group': lambda s, n: 'Topic'})).group(1)
        status = (re.search(r'\*\*Status:\*\*\s*(\w+)', content) or type('', (), {'group': lambda s, n: 'stub'})).group(1)
        summ_m = re.search(r'## Summary\s*\n+([^#\n][^\n]*)', content)
        summ = (summ_m.group(1).strip()[:80] + "...") if summ_m and len(summ_m.group(1)) > 80 else (summ_m.group(1).strip() if summ_m else "—")
        rows.append(f"| [{slug}](topics/{t_file}) | {type_} | {status} | {summ} |")
    md = f"# Wiki Index\n\nMaster catalog of all pages. Updated automatically on every ingest.\n\n| Page | Type | Status | Summary |\n|---|---|---|---|\n" + "\n".join(rows) + f"\n\n---\n\n*Last updated: {datetime.now().strftime('%Y-%m-%d')}*\n*Total pages: {len(topic_files)}*\n"
    open(INDEX_PATH, "w", encoding="utf-8").write(md)


def _append_log(new_sources, created, updated):
    entry = f"\n## {datetime.now().strftime('%Y-%m-%d')} — Ingest\n\n**Sources:** {', '.join(f'[{sl}] ({fn})' for fn, sl in new_sources)}\n**Created:** {', '.join(created) or '(none)'}\n**Updated:** {', '.join(updated) or '(none)'}\n"
    if os.path.exists(LOG_PATH):
        existing = open(LOG_PATH, encoding="utf-8").read()
        content = existing.replace("---\n", f"---\n{entry}", 1) if "---" in existing else existing + entry
    else:
        content = f"# Activity Log\n\nAppend-only record of all wiki operations.\n\n---\n{entry}"
    open(LOG_PATH, "w", encoding="utf-8").write(content)


# ── Query ─────────────────────────────────────────────────────────────────────

def run_query(question: str):
    print(f'Querying Wiki: "{question}"')
    topic_files = [f for f in os.listdir(TOPICS_DIR) if f.endswith(".md")]
    if not topic_files:
        print("Wiki is empty. Run ingest first.")
        return False

    query_words = set(re.findall(r'\w+', question.lower()))
    scored = []
    for t_file in topic_files:
        content = open(os.path.join(TOPICS_DIR, t_file), encoding="utf-8").read().lower()
        scored.append((t_file[:-3], sum(1 for w in query_words if w in content), os.path.join(TOPICS_DIR, t_file)))
    scored.sort(key=lambda x: x[1], reverse=True)
    selected = scored[:5] or [(f[:-3], 0, os.path.join(TOPICS_DIR, f)) for f in topic_files[:3]]

    context = "\n\n".join(f"--- {slug} ---\n{open(path, encoding='utf-8').read()}" for slug, _, path in selected)

    if GEMINI_API_KEY:
        answer = call_gemini(f"Answer using ONLY these wiki pages:\n{context}\n\nQuestion: {question}\n\nCite page slugs inline, e.g. [ro-ils]. End with Sources, Confidence, Gaps.")
    else:
        answer = f"Mock answer for: {question}\nSources loaded: {', '.join(s for s, _, _ in selected)}"

    print(f"\n{'='*50}\n{answer}\n{'='*50}\n")
    sp = os.environ.get("GITHUB_STEP_SUMMARY")
    if sp:
        open(sp, "w", encoding="utf-8").write(f"### Query: *\"{question}\"*\n\n{answer}")
    return True


# ── Promote ───────────────────────────────────────────────────────────────────

def run_promote(filename: str):
    output_dir = os.path.join(WORKSPACE_DIR, "output")
    src = os.path.join(output_dir, filename)
    if not os.path.exists(src) and not filename.endswith(".md"):
        src = src + ".md"
        filename = filename + ".md"
    if not os.path.exists(src):
        print(f"File not found: {src}")
        return False
    dest = os.path.join(RAW_DIR, filename)
    open(dest, "w", encoding="utf-8").write(open(src, encoding="utf-8").read())
    print(f"Promoted {filename} to raw/. Running ingest + lint...")
    return run_ingest() and run_lint()


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python workflow.py [ingest|query <question>|lint|promote <file>]")
        sys.exit(1)
    cmd = sys.argv[1].lower()
    if cmd == "ingest":
        sys.exit(0 if run_ingest() else 1)
    elif cmd == "query":
        if len(sys.argv) < 3:
            print("Usage: python workflow.py query \"your question\"")
            sys.exit(1)
        sys.exit(0 if run_query(sys.argv[2]) else 1)
    elif cmd == "lint":
        sys.exit(0 if run_lint() else 1)
    elif cmd == "promote":
        if len(sys.argv) < 3:
            print("Usage: python workflow.py promote <filename>")
            sys.exit(1)
        sys.exit(0 if run_promote(sys.argv[2]) else 1)
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
