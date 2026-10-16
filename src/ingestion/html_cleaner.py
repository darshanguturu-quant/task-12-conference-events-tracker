"""HTML sanitization and DOM cleaner for token-efficient event extraction."""

import re
from bs4 import BeautifulSoup


def clean_html_content(raw_html: str) -> str:
    """Sanitize raw HTML into structured, readable plain text preserving key data."""
    if not raw_html:
        return ""

    soup = BeautifulSoup(raw_html, "html.parser")

    # Remove non-content elements
    for tag in soup(["script", "style", "noscript", "iframe", "svg", "header", "footer", "nav"]):
        tag.decompose()

    # Unwrap inline styling tags so text flows naturally
    for inline_tag in list(soup(["strong", "b", "em", "i", "span", "code", "small"])):
        inline_tag.unwrap()
    soup.smooth()

    # Extract tables into text rows
    for table in soup.find_all("table"):
        table_lines = []
        for row in table.find_all("tr"):
            cols = [col.get_text(strip=True) for col in row.find_all(["th", "td"])]
            if cols:
                table_lines.append(" | ".join(cols))
        if table_lines:
            table_replacement = "\n" + "\n".join(table_lines) + "\n"
            table.replace_with(table_replacement)

    # Format links: [Anchor Text](href)
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"].strip()
        if text and href and not href.startswith("#") and not href.startswith("javascript:"):
            a.replace_with(f" [{text}]({href}) ")

    # Get cleaned text
    text = soup.get_text(separator="\n")

    # Clean redundant whitespace
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()
