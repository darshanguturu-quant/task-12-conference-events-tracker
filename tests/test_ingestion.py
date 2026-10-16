"""Tests for HTML cleaner, feed collector, and multi-format document reading."""

from pathlib import Path
from src.ingestion.collector import FeedCollector
from src.ingestion.html_cleaner import clean_html_content


def test_clean_html_content():
    raw_html = """
    <html>
      <head><script>var x = 1;</script><style>body { color: red; }</style></head>
      <body>
        <nav><a href="/skip">Skip</a></nav>
        <h1>Cloud Summit 2026</h1>
        <p>Join us in <strong>Seattle</strong>.</p>
        <table>
          <tr><th>Tier</th><th>Price</th></tr>
          <tr><td>Gold</td><td>$5,000</td></tr>
        </table>
        <a href="https://cloudsummit.io">Official Site</a>
        <footer>Copyright 2026</footer>
      </body>
    </html>
    """
    cleaned = clean_html_content(raw_html)

    assert "Cloud Summit 2026" in cleaned
    assert "Join us in Seattle." in cleaned
    assert "Gold | $5,000" in cleaned
    assert "[Official Site](https://cloudsummit.io)" in cleaned
    assert "var x = 1" not in cleaned
    assert "color: red" not in cleaned
    assert "Copyright" not in cleaned


def test_feed_collector_html(tmp_path: Path):
    html_file = tmp_path / "event.html"
    html_file.write_text("<h1>PyCon 2026</h1><p>Date: June 10, 2026</p>", encoding="utf-8")

    collector = FeedCollector()
    items = collector.collect_from_file(html_file)

    assert len(items) == 1
    assert items[0].content_type == "html"
    assert "PyCon 2026" in items[0].raw_text


def test_feed_collector_json(tmp_path: Path):
    json_file = tmp_path / "events.json"
    json_file.write_text('[{"name": "E1", "url": "http://e1.com"}, {"name": "E2", "url": "http://e2.com"}]', encoding="utf-8")

    collector = FeedCollector()
    items = collector.collect_from_file(json_file)

    assert len(items) == 2
    assert items[0].content_type == "json"
    assert "E1" in items[0].title


def test_feed_collector_rss(tmp_path: Path):
    xml_file = tmp_path / "feed.xml"
    xml_file.write_text(
        """<rss version="2.0">
          <channel>
            <item>
              <title>MLConf 2026</title>
              <link>http://mlconf.com</link>
              <description>CFP deadline: 2026-11-01</description>
            </item>
          </channel>
        </rss>""",
        encoding="utf-8",
    )

    collector = FeedCollector()
    items = collector.collect_from_file(xml_file)

    assert len(items) == 1
    assert items[0].content_type == "rss"
    assert "MLConf 2026" in items[0].raw_text
