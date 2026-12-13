#!/usr/bin/env python3
"""
Plot how many papers this list has, month by month, from README.md.

Dependencies: pip install matplotlib
Usage: python3 scripts/generate_growth.py

Writes assets/paper_growth.png (light) and assets/paper_growth_dark.png (dark).
Each paper is counted once even if it appears in several sections. The month comes
from the arXiv ID when there is one, else from a "YYYY.MM" near the start of the line;
year-only entries count as June of that year. Entries with no date are left out.
"""

import re
from collections import Counter
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"
START = (2023, 1)  # earlier papers are folded into the starting total

ID_RE = re.compile(r"arxiv\.org/(?:abs|pdf|html)/(\d{2})(\d{2})\.\d{4,5}")
MONTH_RE = re.compile(r"\b((?:19|20)\d{2})\.(\d{2})\b")
YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
URL_RE = re.compile(r"\]\((\S+?)\)")

THEMES = {
    "light": {"surface": "#f7f9f9", "ink": "#152f39", "muted": "#51666e",
              "grid": "#dce5e6", "line": "#00786f", "bar": "#85c9be", "partial": "#ad491e"},
    "dark": {"surface": "#101a21", "ink": "#edf5f6", "muted": "#a6bdc5",
             "grid": "#293b45", "line": "#5dd5c1", "bar": "#307e78", "partial": "#ffac73"},
}


def paper_lines():
    lines = README.read_text().split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("## "))
    end = next(i for i, l in enumerate(lines) if l.startswith("# Contact"))
    return [l for l in lines[start:end] if l.startswith("- ")]


def paper_month(line):
    m = ID_RE.search(line)
    if m:
        return 2000 + int(m.group(1)), int(m.group(2))
    head = line[:60]
    m = MONTH_RE.search(head)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = YEAR_RE.search(head)
    if m:
        return int(m.group(1)), 6
    return None


def monthly_counts():
    papers = {}
    for line in paper_lines():
        m = ID_RE.search(line) or URL_RE.search(line)
        key = m.group(0) if m else line
        papers.setdefault(key, paper_month(line))
    dated = [ym for ym in papers.values() if ym]
    return Counter(dated), len(papers) - len(dated)


def months_between(a, b):
    y, m = a
    while (y, m) <= b:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def plot(counts, theme, path):
    t = THEMES[theme]
    today = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    months = list(months_between(START, (today.year, today.month)))
    xs = [date(y, m, 15) for y, m in months]
    new = [counts.get(ym, 0) for ym in months]
    base = sum(v for ym, v in counts.items() if ym < START)
    cum, total = [], base
    for n in new:
        total += n
        cum.append(total)

    # Only complete months belong in the trailing average.
    avg = [sum(new[i-2:i+1]) / 3 for i in range(2, len(new)-1)]
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 5.9), sharex=True, dpi=200)
    fig.subplots_adjust(left=.089, right=.968, top=.84, bottom=.16, hspace=.68)
    fig.patch.set_facecolor(t["surface"])
    for ax in (top, bottom):
        ax.set_facecolor(t["surface"])
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=t["grid"], linewidth=.8)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=t["muted"], labelsize=10, pad=6)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    top.set_xlim(date(*START, 1), date(today.year + (today.month == 12), today.month % 12 + 1, 1))
    top.set_ylim(0, max(1, cum[-1]) * 1.09)
    top.plot(xs, cum, color=t["line"], linewidth=2.8, solid_capstyle="round")
    top.fill_between(xs, cum, color=t["line"], alpha=.09, linewidth=0)
    top.plot(xs[-1], cum[-1], "o", color=t["line"], markersize=7)
    fig.text(.034, .915, "Cumulative publications", size=18, weight="bold", color=t["ink"])
    fig.text(.966, .915, f"{cum[-1]:,} dated papers", size=14, ha="right",
             weight="bold", color=t["line"])

    fig.text(.034, .497, "Papers per month", size=15, weight="bold", color=t["ink"])
    bars = bottom.bar(xs, new, width=21, color=t["bar"], linewidth=0)
    bars[-1].set_color(t["partial"])
    bottom.set_ylim(0, max(1, max(new)) * 1.16)
    bottom.plot(xs[2:-1], avg, color=t["line"], linewidth=2.5, label="3-month trailing average")
    bottom.plot(xs[-2], avg[-1], "o", color=t["line"], markersize=6)
    bottom.legend(loc="center right", bbox_to_anchor=(.976, .51), bbox_transform=fig.transFigure,
                  frameon=False, labelcolor=t["muted"], fontsize=11)
    peak = max(range(len(new) - 1), key=new.__getitem__)
    bottom.annotate(str(new[peak]), (xs[peak], new[peak]), xytext=(0, 5),
                    textcoords="offset points", ha="center", color=t["ink"], weight="bold")
    ticks = [d for d in xs if d.month in (1, 7)]
    bottom.set_xticks(ticks, [d.strftime("%b %Y") for d in ticks])
    fig.text(.034, .045, f"Includes earlier papers in the starting total  ·  {today:%d %b %Y}",
             size=10, color=t["muted"])
    fig.text(.966, .045, f"{today:%b %Y} is partial  ·  {new[-1]} papers", ha="right",
             size=10, weight="bold", color=t["partial"])
    fig.savefig(path, facecolor=t["surface"])
    plt.close(fig)


def main():
    counts, undated = monthly_counts()
    ASSETS.mkdir(exist_ok=True)
    plot(counts, "light", ASSETS / "paper_growth.png")
    plot(counts, "dark", ASSETS / "paper_growth_dark.png")
    print(f"{sum(counts.values())} dated papers ({undated} undated, not plotted)")


if __name__ == "__main__":
    main()
