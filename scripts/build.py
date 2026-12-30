"""Assemble semantic lesson fragments; curriculum headings own the navigation."""
import argparse
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LIVE = {"DS01", "DS03", "DS06", "DS09", "DS10", "DS11", "DS12", "DS13", "DS14", "DS15", "DS20", "DS21", "DS22"}


def modules():
    return re.findall(r"^\| (DS\d\d) \| (\d+|\+) \| (.*?) \| (.*?) \|$",
                      (ROOT / "CURRICULUM.md").read_text(), re.M)


def build():
    rows = [row for row in modules() if (ROOT / "lessons" / f"{row[0]}.html").is_file()]
    nav, weeks, intensive, lessons, options = [], [], [], [], []
    groups = {"DS01": "Models & guarantees", "DS07": "Distribution & coordination",
              "DS11": "Effects & replay", "DS16": "Load & recovery"}
    for i, (key, week, title, outcome) in enumerate(rows):
        if key in groups:
            if nav:
                nav.append("</ul>")
            nav.append(f"<p>{groups[key]}</p><ul>")
        nav.append(f'<li><a href="#{key}">{key} · {escape(title)} {"(+)" if week == "+" else ""}</a></li>')
        fragment = (ROOT / "lessons" / f"{key}.html").read_text()
        previous = f'<a data-step="prev" rel="prev" href="#{rows[i-1][0]}">← Previous: {rows[i-1][0]}</a>' if i else '<a data-step="prev" href="#home">← Overview</a>'
        following = f'<a data-step="next" rel="next" href="#{rows[i+1][0]}">Next: {rows[i+1][0]} →</a>' if i+1 < len(rows) else '<a data-step="next" href="#tracker">Record your evidence →</a>'
        lessons.append(f'<article id="{key}" class="lesson" data-week="{week}" tabindex="-1" aria-labelledby="{key}-title">'
                       f'<p class="eyebrow">{key} · {"Further study" if week == "+" else "Week " + week}</p>'
                       f'<h2 id="{key}-title">{escape(title)}</h2><p><strong>Outcome:</strong> {escape(outcome)}</p>'
                       f'<p class="links"><a href="#{key}-lab">Experiment</a> <a href="#{key}-assess">Assessment</a></p>'
                       f'{fragment}<footer class="links">{previous} <a href="#tracker" data-record="{key}">Record evidence</a> {following}</footer></article>')
        options.append(f'<option value="{key}" data-live="{str(key in LIVE).lower()}">{key} · {escape(title)}</option>')
    for week in sorted({w for _, w, _, _ in rows if w != "+"}, key=int):
        links = "".join(f'<li><a href="#{key}">{key} · {escape(title)}</a></li>' for key, w, title, _ in rows if w == week)
        weeks.append(f'<h3 id="week-{week}">Week {week}</h3><ol>{links}</ol>')
        intensive.append(f'<p>Week {week}</p><ul>{links}</ul>')
    page = (ROOT / "assets/shell.html").read_text()
    for name, content in (("NAV", nav + ["</ul>"]), ("INTENSIVE", intensive), ("WEEKS", weeks),
                          ("LESSONS", lessons), ("OPTIONS", options)):
        page = page.replace(f"<!--{name}-->", "\n".join(content))
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    page = ROOT / "index.html"
    if args.check:
        if page.read_text() != build():
            raise SystemExit("index.html is stale: run make build")
    else:
        page.write_text(build())
