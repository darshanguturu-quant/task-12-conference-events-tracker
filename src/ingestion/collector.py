"""Multi-source event collector supporting local files, JSON feeds, HTML pages, and RSS feeds."""

from dataclasses import dataclass
import json
from pathlib import Path
from typing import List, Optional
import xml.etree.ElementTree as ET

from src.ingestion.html_cleaner import clean_html_content


@dataclass
class RawFeedItem:
    """An ingested raw document ready for structured extraction."""
    source_url: str
    content_type: str  # 'html', 'json', 'rss', 'text'
    title: str
    raw_text: str


class FeedCollector:
    """Collects documents from files, feeds, and directory paths."""

    def collect_from_file(self, file_path: Path) -> List[RawFeedItem]:
        """Ingest a single local file (HTML, JSON, or XML/RSS)."""
        path = Path(file_path)
        if not path.exists():
            return []

        suffix = path.suffix.lower()
        content = path.read_text(encoding="utf-8", errors="replace")

        if suffix in [".html", ".htm"]:
            cleaned = clean_html_content(content)
            return [
                RawFeedItem(
                    source_url=f"file:///{path.resolve()}",
                    content_type="html",
                    title=path.stem.replace("_", " ").title(),
                    raw_text=cleaned,
                )
            ]

        if suffix in [".json"]:
            try:
                data = json.loads(content)
                items: List[RawFeedItem] = []
                if isinstance(data, list):
                    for idx, entry in enumerate(data):
                        txt = json.dumps(entry, indent=2)
                        items.append(
                            RawFeedItem(
                                source_url=entry.get("url") or f"file:///{path.resolve()}#{idx}",
                                content_type="json",
                                title=entry.get("name") or f"Event {idx+1}",
                                raw_text=txt,
                            )
                        )
                elif isinstance(data, dict):
                    # Check for list key like 'events' or 'conferences'
                    events_list = data.get("events") or data.get("conferences") or [data]
                    for idx, entry in enumerate(events_list):
                        items.append(
                            RawFeedItem(
                                source_url=entry.get("url") or f"file:///{path.resolve()}#{idx}",
                                content_type="json",
                                title=entry.get("name") or f"Event {idx+1}",
                                raw_text=json.dumps(entry, indent=2),
                            )
                        )
                return items
            except Exception:
                return []

        if suffix in [".xml", ".rss"]:
            try:
                root = ET.fromstring(content)
                items = []
                # Find <item> or <entry> tags
                for elem in root.findall(".//item") + root.findall(".//entry"):
                    title_elem = elem.find("title")
                    link_elem = elem.find("link")
                    desc_elem = elem.find("description")
                    if desc_elem is None:
                        desc_elem = elem.find("summary")
                    if desc_elem is None:
                        desc_elem = elem.find("content")

                    title = title_elem.text if (title_elem is not None and title_elem.text) else "Untitled Event"
                    link = (
                        link_elem.text
                        if (link_elem is not None and link_elem.text)
                        else (link_elem.attrib.get("href", "") if link_elem is not None else "")
                    )
                    desc_raw = desc_elem.text if (desc_elem is not None and desc_elem.text) else ""
                    cleaned_desc = clean_html_content(desc_raw)

                    full_text = f"Title: {title}\nURL: {link}\nDetails:\n{cleaned_desc}"
                    items.append(
                        RawFeedItem(
                            source_url=link or f"file:///{path.resolve()}",
                            content_type="rss",
                            title=title,
                            raw_text=full_text,
                        )
                    )
                return items
            except Exception:
                return []

        # Default fallback plain text
        return [
            RawFeedItem(
                source_url=f"file:///{path.resolve()}",
                content_type="text",
                title=path.stem,
                raw_text=content,
            )
        ]

    def collect_from_directory(self, dir_path: Path) -> List[RawFeedItem]:
        """Recursively collect all feed files from a directory."""
        path = Path(dir_path)
        if not path.is_dir():
            return []

        all_items: List[RawFeedItem] = []
        for f in path.glob("*"):
            if f.is_file() and f.suffix.lower() in [".html", ".htm", ".json", ".xml", ".rss"]:
                all_items.extend(self.collect_from_file(f))
        return all_items
