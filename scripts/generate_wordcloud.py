#!/usr/bin/env python3
"""
Generate a word cloud and frequency table from paper titles in README.md.

Dependencies: pip install wordcloud matplotlib
Usage: python3 scripts/generate_wordcloud.py
"""

import re
from collections import Counter
from pathlib import Path

from PIL import ImageOps
from wordcloud import WordCloud
from matplotlib import font_manager


# Project root (one level up from scripts/)
ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
OUTPUT = ROOT / "assets" / "wordcloud.png"

# Stop words: common English + domain-generic filler words
STOP_WORDS = {
    # common English
    "a", "an", "the", "and", "or", "but", "in", "on", "of", "to", "is", "it",
    "at", "by", "as", "be", "we", "do", "no", "so", "if", "up", "are", "was",
    "not", "can", "has", "had", "its", "all", "any", "our", "out", "own", "how",
    "few", "new", "one", "two", "more", "most", "each", "some", "than", "that",
    "this", "them", "they", "then", "very", "also", "been", "from", "have",
    "here", "just", "like", "into", "over", "such", "what", "when", "will",
    "with", "both", "only", "does", "done", "same", "much", "many", "well",
    "back", "even", "take", "make", "made", "need", "used", "while", "about",
    "after", "being", "could", "every", "first", "given", "other", "since",
    "still", "their", "there", "these", "those", "under", "until", "where",
    "which", "would", "your", "between", "through", "during", "before",
    # domain-generic filler
    "for", "via", "based", "using", "towards", "toward", "without", "beyond",
    "across", "against", "within", "whether", "approach", "approaches",
    "method", "methods", "framework", "model", "models", "system", "systems",
    "humanoid", "humanoids", "robot", "robots", "learning",
    "novel", "simple", "efficient", "effective",
}

# Regex to match paper entries: - [venue](url), Title...
ENTRY_RE = re.compile(
    r"^- 🌟?\[.*?\]\(.*?\),\s*"       # - [venue](url),
    r"(?:🌟\s*)?"                    # optional star prefix
    r"(.+?)$",                       # capture the title (rest of line before optional ,  [website])
    re.MULTILINE,
)


def extract_titles(readme_text: str) -> list[str]:
    """Extract paper titles from README markdown entries."""
    titles = []
    for match in ENTRY_RE.finditer(readme_text):
        title = match.group(1).strip()
        # Remove trailing website/code links: , [website](url) or , [code](url)
        title = re.sub(r",\s*\[[\w]+\]\(.*?\)\s*$", "", title)
        # Remove any remaining markdown links that leaked through
        title = re.sub(r"\[.*?\]\(.*?\)", "", title)
        titles.append(title.strip())
    return titles


def tokenize(titles: list[str]) -> list[str]:
    """Tokenize titles into lowercase words, filtering stop words and short tokens."""
    words = []
    for title in titles:
        for word in re.findall(r"[A-Za-z][A-Za-z0-9-]*", title):
            w = word.lower().strip("-")
            if len(w) > 1 and w not in STOP_WORDS:
                words.append(w)
    return words


def print_frequency_table(counter: Counter, top_n: int = 40) -> None:
    """Print a formatted word frequency table."""
    print(f"\n{'Rank':<6}{'Word':<30}{'Count':<8}")
    print("-" * 44)
    for rank, (word, count) in enumerate(counter.most_common(top_n), 1):
        print(f"{rank:<6}{word:<30}{count:<8}")
    print(f"\nTotal unique words: {len(counter)}")
    print(f"Total word count: {sum(counter.values())}")


def generate_wordcloud(counter: Counter, output_path: Path) -> None:
    """Generate and save a word cloud PNG."""
    colors = ("#152f39", "#00786f", "#276373", "#51666e", "#397d79")
    wc = WordCloud(
        width=1680, height=500, margin=18, background_color="white",
        font_path=font_manager.findfont("DejaVu Sans"), random_state=42,
        max_words=38, min_font_size=24, prefer_horizontal=1, relative_scaling=.45,
    )
    wc.generate_from_frequencies(counter)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    for dark in (False, True):
        palette = ("#edf5f6", "#5dd5c1", "#9ac9df", "#a6bdc5", "#81bcb8") if dark else colors
        wc.background_color = "#101a21" if dark else "#f7f9f9"
        wc.recolor(color_func=lambda word, **kw: palette[sum(map(ord, word)) % len(palette)])
        image = ImageOps.expand(wc.to_image(), border=(60, 40), fill=wc.background_color)
        image.save(output_path.with_name("wordcloud_dark.png") if dark else output_path)


def main() -> None:
    readme_text = README.read_text(encoding="utf-8")
    titles = extract_titles(readme_text)
    print(f"Extracted {len(titles)} paper titles from README.md")

    words = tokenize(titles)
    counter = Counter(words)

    print_frequency_table(counter)
    generate_wordcloud(counter, OUTPUT)


if __name__ == "__main__":
    main()
