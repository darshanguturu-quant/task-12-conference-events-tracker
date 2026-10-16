"""Claude CLI Runner for structured LLM event extraction."""

import os
import shutil
import subprocess
from typing import Optional


class ClaudeExtractionRunner:
    """Invokes `claude -p` using CLAUDE_KEY environment variable."""

    def __init__(self, timeout_seconds: int = 20):
        self.timeout = timeout_seconds
        self.claude_bin = shutil.which("claude")
        self.claude_key = os.getenv("CLAUDE_KEY", "")

    @property
    def is_available(self) -> bool:
        """True if `claude` CLI and key are available."""
        return bool(self.claude_bin and self.claude_key)

    def extract_event_json(self, raw_text: str, source_url: str) -> Optional[str]:
        """Prompt Claude to extract structured conference JSON from text."""
        if not self.is_available:
            return None

        prompt = f"""You are a precise technical conference intelligence extractor.
CRITICAL ANTI-HALLUCINATION GUARDRAILS:
1. NEVER invent or guess dates, CFP deadlines, or sponsorship fees.
2. If CFP deadline or sponsorship information is not explicitly stated in the source text below, output null.
3. Every fact must be directly grounded in the provided text.

Extract the conference details from the text below into a single valid JSON object with these exact keys:
{{
  "name": "Full Conference Name",
  "website_url": "Official Website URL",
  "location": {{
    "city": "City name or null",
    "country": "Country name or null",
    "venue": "Venue name or null",
    "is_virtual": true/false
  }},
  "topics": ["AI/ML", "Cloud", etc],
  "event_type": "Conference",
  "start_date": "YYYY-MM-DD or null",
  "end_date": "YYYY-MM-DD or null",
  "cfp": {{
    "cfp_url": "URL or null",
    "deadline": "YYYY-MM-DD or null",
    "status": "OPEN or CLOSED or UNANNOUNCED",
    "submission_format": "Short description or null"
  }},
  "sponsorship_tiers": [
    {{
      "tier_name": "Tier Name",
      "price_usd": 5000.0,
      "perks": ["Logo on website", "2 passes"]
    }}
  ],
  "sponsorship_deadline": "YYYY-MM-DD or null"
}}

SOURCE URL: {source_url}
TEXT CONTENT:
{raw_text[:4000]}

Respond ONLY with the JSON object, enclosed in ```json and ``` code blocks.
"""
        try:
            res = subprocess.run(
                [self.claude_bin, "-p", prompt],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
            return None
        except Exception:
            return None
