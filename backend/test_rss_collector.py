import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from rss_collector import collect, parse_feed, process_articles, write_edition


class RssCollectorTests(unittest.TestCase):
    def test_parses_rss_article_and_extracts_summary(self):
        xml_data = b"""<?xml version="1.0"?>
        <rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
          <channel>
            <item>
              <title>Energy research update</title>
              <link>https://example.com/story?utm_source=feed</link>
              <description><![CDATA[<p>Researchers announced a major energy breakthrough. The team tested a new battery design. The results could help renewable power.</p>]]></description>
              <pubDate>Fri, 02 Jan 2026 10:00:00 GMT</pubDate>
              <media:thumbnail url="https://example.com/image.jpg" />
            </item>
          </channel>
        </rss>"""

        articles = parse_feed(xml_data, "Example News", "science")

        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0]["title"], "Energy research update")
        self.assertEqual(articles[0]["imageUrl"], "https://example.com/image.jpg")
        self.assertEqual(articles[0]["publishedAt"].tzinfo, timezone.utc)
        self.assertEqual(len(articles[0]["summary"].split(". ")), 2)

    def test_parses_atom_links_and_content(self):
        xml_data = b"""<?xml version="1.0"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <title>Technology headline</title>
            <link rel="alternate" href="https://example.com/tech" />
            <updated>2026-01-02T10:00:00Z</updated>
            <summary>Researchers published important results today.</summary>
          </entry>
        </feed>"""

        articles = parse_feed(xml_data, "Example News", "technology")

        self.assertEqual(articles[0]["url"], "https://example.com/tech")
        self.assertEqual(articles[0]["description"], "Researchers published important results today.")

    def test_ignores_non_http_article_links(self):
        xml_data = b"""<rss><channel><item>
          <title>Unsafe link</title>
          <link>javascript:alert(1)</link>
        </item></channel></rss>"""

        self.assertEqual(parse_feed(xml_data, "Example News", "general"), [])

    def test_deduplicates_urls_and_filters_unselected_categories(self):
        now = datetime(2026, 1, 2, 12, tzinfo=timezone.utc)
        articles = [
            {
                "title": "Short copy",
                "description": "Brief",
                "url": "https://example.com/story?utm_source=one#top",
                "publishedAt": now,
                "category": "technology",
            },
            {
                "title": "Better copy",
                "description": "A longer publisher summary.",
                "url": "https://example.com/story?utm_source=two",
                "publishedAt": now,
                "category": "technology",
            },
            {
                "title": "Unwanted category",
                "description": "Not selected",
                "url": "https://example.com/world",
                "publishedAt": now,
                "category": "world",
            },
        ]

        result = process_articles(articles, {"technology"}, now)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Better copy")
        self.assertEqual(result[0]["url"], "https://example.com/story")

    def test_writes_latest_and_timestamped_local_editions(self):
        now = datetime(2026, 1, 2, 2, 30, tzinfo=timezone.utc)
        article = {
            "title": "Morning headline",
            "description": "A short story.",
            "summary": "A short story.",
            "url": "https://example.com/story",
            "imageUrl": None,
            "author": None,
            "publishedAt": now,
            "source": "Example News",
            "category": "world",
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory)
            payload = write_edition([article], [], output, now)

            latest = json.loads((output / "latest.json").read_text(encoding="utf-8"))
            archived = json.loads(
                (output / "editions" / "2026-01-02-morning.json").read_text(encoding="utf-8")
            )

        self.assertEqual(payload["edition"], "morning")
        self.assertEqual(latest["articleCount"], 1)
        self.assertEqual(archived["articles"][0]["publishedAt"], now.isoformat())

    def test_collection_caps_the_edition_at_sixty_articles(self):
        published = datetime(2026, 1, 2, 12, tzinfo=timezone.utc)
        feed_articles = [
            {
                "title": f"Headline {index}",
                "description": "A story from today's news.",
                "url": f"https://example.com/story-{index}",
                "publishedAt": published,
                "category": "general",
            }
            for index in range(80)
        ]

        with patch("rss_collector.fetch_feed", return_value=feed_articles):
            articles, warnings = collect(
                feeds=[("Example News", "general", "https://example.com/rss")],
                interests={"general"},
            )

        self.assertEqual(len(articles), 60)
        self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()
