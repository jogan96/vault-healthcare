import re
import sys
from pathlib import Path

p = Path("app/static/index.html")
if not p.exists():
    sys.exit("app/static/index.html not found. Run this from the repo root.")
s = p.read_text(encoding="utf-8")
done = []


def sub(name, pattern, repl, flags=0, count=1):
    global s
    new, n = re.subn(pattern, lambda m: repl, s, count=count, flags=flags)
    if n == 0:
        sys.exit(f"STOP: could not find the lines for '{name}'. Send me that part of your index.html.")
    s = new
    done.append(f"{name} ({n})")


sub("remove Google Fonts import", r"\n[ \t]*@import url\('https://fonts\.googleapis\.com[^\n]*\n", "\n")
sub("heading font fallback", r'"Manrope", sans-serif', '"Segoe UI", system-ui, sans-serif', count=0)
sub("stack the overview", r"\.content-grid \{[^}]*\}",
    ".content-grid { display: grid; grid-template-columns: 1fr; gap: 15px; }\n"
    "    #problem { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 26px 32px; }\n"
    "    @media (max-width: 900px) { #problem { grid-template-columns: 1fr; } }")
m = re.search(r"\.stats-grid \{ display: grid; grid-template-columns: repeat\(4,", s)
if not m:
    sys.exit("STOP: could not find '.stats-grid' (3 KPI cards per row). Send me that part of your index.html.")
s = s.replace(m.group(0), m.group(0).replace("repeat(4,", "repeat(3,"), 1)
done.append("3 KPI cards per row (1)")
sub("KPI label only under the value", r'add\(top, "span", stat\.label\);', 'add(top, "span", "");')
sub("KPI number format", r'add\(card, "div", units\[stat\.unit\] \? units\[stat\.unit\]\(stat\.value\) : String\(stat\.value\), "stat-value"\);',
    'add(card, "div", fmtUnit(stat.unit, stat.value), "stat-value");')
sub("new chart types", r"\(section\.charts \|\| \[\]\)\.forEach\(chart => renderBars\(sectionBlock, chart\.title, chart\.items, units\[chart\.unit\] \|\| \(v => String\(v\)\), null\)\);",
    "(section.charts || []).forEach(chart => renderChart(sectionBlock, chart));")
sub("load charts.js", r"<script>(\s*)const \$ = id", '<script src="/static/charts.js"></script>\n  <script>\\1const $ = id')
sub("reminder hint", r"Choose the option that accurately reflects the documented reminder status\.", "Choose “Not sent” if no reminder has been sent.")
sub("privacy note", r"Demo inputs are processed for the prediction request and are not intentionally stored by this interface\.",
    "Nothing you enter is stored. Each request is scored and discarded.")
sub("muted text contrast", r"--muted-2: #718990;", "--muted-2: #8ba2a9;")
sub("larger small print", r"font-size: \.(?:6\d|7[0-4]?)rem", "font-size: .78rem", count=0)
p.write_text(s, encoding="utf-8")
print("Patched app/static/index.html:")
for d in done:
    print("  -", d)