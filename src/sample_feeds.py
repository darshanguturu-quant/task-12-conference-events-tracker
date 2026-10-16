"""Generates high-fidelity offline sample feeds (HTML, JSON, RSS) for testing and evaluation."""

import json
from pathlib import Path
from typing import List


def generate_sample_feeds(target_dir: Path) -> List[Path]:
    """Populate directory with representative conference feeds across formats."""
    dir_path = Path(target_dir)
    dir_path.mkdir(parents=True, exist_ok=True)

    # 1. HTML Conference Page: NeurIPS Agents Summit 2026
    html_content = """<!DOCTYPE html>
<html>
<head><title>NeurIPS Agents Summit 2026</title></head>
<body>
  <header><nav><a href="/home">Home</a><a href="/about">About</a></nav></header>
  <main>
    <h1>NeurIPS Agents Summit 2026</h1>
    <p class="tagline">The premier global gathering on autonomous reasoning and multi-agent systems.</p>
    
    <section id="details">
      <h2>Event Details</h2>
      <p><strong>Dates:</strong> December 10-12, 2026</p>
      <p><strong>Location:</strong> San Francisco, USA</p>
      <p><strong>Venue:</strong> Moscone Center West (Hybrid / Virtual Option available)</p>
      <p><strong>Topics:</strong> AI/ML, LLM Reasoning, Autonomous Agents, Multi-Agent Systems, Safety</p>
      <p><strong>Website:</strong> <a href="https://agents-summit.ai">https://agents-summit.ai</a></p>
    </section>

    <section id="cfp">
      <h2>Call for Proposals (CFP)</h2>
      <p>We invite original research abstracts, developer architectures, and production case studies.</p>
      <p><strong>CFP Deadline:</strong> October 20, 2026 (23:59 UTC)</p>
      <p><strong>Portal:</strong> <a href="https://sessionize.com/agents-summit-2026">Submit on Sessionize</a></p>
      <p>Format: 300-500 word abstract with 3 key architectural takeaways.</p>
    </section>

    <section id="sponsorship">
      <h2>Corporate Sponsorship Opportunities</h2>
      <table>
        <tr><th>Tier</th><th>Price</th><th>Benefits</th></tr>
        <tr><td>Platinum</td><td>$25,000</td><td>Keynote opening mention, double booth, 10 full passes</td></tr>
        <tr><td>Gold</td><td>$12,000</td><td>Standard booth, workshop slot, 5 full passes</td></tr>
        <tr><td>Silver</td><td>$5,000</td><td>Branding on main stage, 2 full passes</td></tr>
      </table>
      <p>Sponsorship deadline: November 01, 2026.</p>
    </section>
  </main>
  <footer><p>© 2026 Agents Summit Org</p></footer>
</body>
</html>
"""
    html_file = dir_path / "neurips_agents_summit.html"
    html_file.write_text(html_content, encoding="utf-8")

    # 2. JSON Aggregator Feed: 3 distinct conferences
    json_feed = [
        {
            "name": "CloudNative Con 2026",
            "url": "https://cloudnativecon.io",
            "location": {
                "city": "Seattle",
                "country": "USA",
                "venue": "Seattle Convention Center",
                "is_virtual": False
            },
            "topics": ["Cloud", "DevOps", "Kubernetes", "Distributed Systems"],
            "event_type": "Conference",
            "start_date": "2026-11-20",
            "end_date": "2026-11-23",
            "cfp": {
                "cfp_url": "https://cloudnativecon.io/cfp",
                "deadline": "2026-11-02",
                "status": "OPEN",
                "submission_format": "Technical talk proposal (45 minutes)"
            },
            "sponsorship_tiers": [
                {"tier_name": "Diamond", "price_usd": 30000.0, "perks": ["Premier Booth", "Keynote Intro"]},
                {"tier_name": "Gold", "price_usd": 15000.0, "perks": ["Exhibition Booth", "4 Passes"]},
                {"tier_name": "Silver", "price_usd": 7500.0, "perks": ["Logo on Badge", "2 Passes"]}
            ],
            "sponsorship_deadline": "2026-11-10"
        },
        {
            "name": "PyCon Global 2026",
            "url": "https://pycon-global.org",
            "location": {
                "city": "Austin",
                "country": "USA",
                "venue": "Austin Convention Center",
                "is_virtual": True
            },
            "topics": ["Open Source", "Python", "Data", "AI/ML"],
            "event_type": "Conference",
            "start_date": "2026-12-05",
            "end_date": "2026-12-08",
            "cfp": {
                "cfp_url": "https://pycon-global.org/speak",
                "deadline": "2026-11-15",
                "status": "OPEN",
                "submission_format": "Talk or Tutorial"
            },
            "sponsorship_tiers": [
                {"tier_name": "Patron", "price_usd": 10000.0, "perks": ["Main Hall Banner", "Job Board"]},
                {"tier_name": "Supporter", "price_usd": 3000.0, "perks": ["Logo on website"]}
            ]
        },
        {
            "name": "SecOps World Summit 2027",
            "url": "https://secopsworld.com",
            "location": {
                "city": "London",
                "country": "UK",
                "venue": "ExCeL London",
                "is_virtual": False
            },
            "topics": ["Security", "DevOps", "Cloud", "Zero Trust"],
            "event_type": "Summit",
            "start_date": "2027-02-15",
            "end_date": "2027-02-18",
            "cfp": {
                "cfp_url": "https://secopsworld.com/cfp",
                "deadline": "2026-12-20",
                "status": "OPEN",
                "submission_format": "Hands-on Workshop"
            },
            "sponsorship_tiers": [
                {"tier_name": "Gold", "price_usd": 12000.0, "perks": ["Booth"]},
                {"tier_name": "Silver", "price_usd": 6000.0, "perks": ["Flyers in Swag Bag"]}
            ]
        }
    ]
    json_file = dir_path / "tech_events_feed.json"
    json_file.write_text(json.dumps(json_feed, indent=2), encoding="utf-8")

    # 3. RSS / Atom XML Feed: Distributed Systems Forum 2026
    xml_content = """<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0">
  <channel>
    <title>Global Tech CFP Feed</title>
    <link>https://confs-cfp-aggregator.net</link>
    <description>Latest Call for Papers announcements</description>
    <item>
      <title>Distributed Systems Forum 2026</title>
      <link>https://dist-sys-forum.org</link>
      <description>
        Annual meeting on fault-tolerant systems, consensus protocols, and stream processing.
        Dates: 2026-12-18 to 2026-12-20
        Location: Berlin, Germany
        Topics: Distributed Systems, High Throughput, Cloud, Reliability
        CFP Deadline: 2026-11-25
        CFP Portal: https://papercall.io/dist-sys-2026
        Gold Sponsorship: $8,000. Silver Sponsorship: $4,000.
      </description>
    </item>
  </channel>
</rss>
"""
    xml_file = dir_path / "cfp_announcements.xml"
    xml_file.write_text(xml_content, encoding="utf-8")

    return [html_file, json_file, xml_file]
