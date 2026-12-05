import argparse
import concurrent.futures
import html
import json
import logging
import os
import re
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo


FEEDS = (
    ("BBC News", "world", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("BBC News", "business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("BBC News", "technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("BBC News", "science", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
    ("The Guardian", "world", "https://www.theguardian.com/world/rss"),
    ("The Guardian", "business", "https://www.theguardian.com/business/rss"),
    ("The Guardian", "technology", "https://www.theguardian.com/technology/rss"),
    ("The Guardian", "science", "https://www.theguardian.com/science/rss"),
    ("The Guardian", "sports", "https://www.theguardian.com/sport/rss"),
    ("NPR", "general", "https://feeds.npr.org/1001/rss.xml"),
    ("NPR", "health", "https://feeds.npr.org/1128/rss.xml"),
)

CATEGORIES = ("general", "world", "business", "technology", "science", "health", "sports")
MAX_ARTICLES = 60
KEYWORDS = {
    "business": {"market", "economy", "business", "company", "trade", "jobs", "finance"},
    "health": {"health", "medical", "medicine", "hospital", "disease", "wellness"},
    "science": {"science", "research", "climate", "energy", "environment", "space"},
    "sports": {"sport", "football", "cricket", "tennis", "league", "championship"},
    "technology": {"technology", "tech", "software", "artificial intelligence", "cyber"},
    "world": {"world", "global", "international", "country", "government", "election"},
}
STOP_WORDS = {
    "about", "after", "also", "and", "are", "because", "been", "before", "being",
    "between", "but", "for", "from", "had", "has", "have", "into", "its", "more",
    "not", "our", "said", "she", "that", "the", "their", "there", "they", "this",
    "was", "were", "what", "when", "where", "which", "who", "will", "with", "would",
}
LOCAL_TIMEZONE = ZoneInfo("Asia/Kolkata")
LOGGER = logging.getLogger("rss_collector")


def _local_name(tag):
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()


def _plain_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _is_web_url(value):
    parsed = urllib.parse.urlsplit(value.strip())
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)


def _child_text(element, names):
    for child in element:
        if _local_name(child.tag) in names:
            return _plain_text(" ".join(child.itertext()))
    return ""


def _article_link(element):
    for child in element:
        if _local_name(child.tag) == "link":
            href = child.attrib.get("href")
            if href and child.attrib.get("rel", "alternate") == "alternate":
                return href.strip()
            text = _plain_text(" ".join(child.itertext()))
            if text and not href:
                return text
    return ""


def _article_image(element):
    for child in element.iter():
        if _local_name(child.tag) in {"content", "thumbnail", "enclosure"}:
            media_type = child.attrib.get("type", "")
            image_url = child.attrib.get("url")
            if (
                image_url
                and _is_web_url(image_url)
                and (not media_type or media_type.startswith("image/"))
            ):
                return image_url
    return None


def _parse_date(value):
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _extract_summary(text, limit=2):
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", _plain_text(text))
        if len(sentence.split()) >= 4
    ]
    if len(sentences) <= limit:
        return " ".join(sentences)

    word_counts = {}
    for word in re.findall(r"[a-zA-Z]{3,}", " ".join(sentences).lower()):
        if word not in STOP_WORDS:
            word_counts[word] = word_counts.get(word, 0) + 1
    ranked = []
    for index, sentence in enumerate(sentences):
        words = [
            word for word in re.findall(r"[a-zA-Z]{3,}", sentence.lower())
            if word not in STOP_WORDS
        ]
        score = sum(word_counts.get(word, 0) for word in words) / max(len(words), 1)
        ranked.append((score + (0.25 if index == 0 else 0), index, sentence))
    selected = sorted(ranked, reverse=True)[:limit]
    return " ".join(sentence for _, _, sentence in sorted(selected, key=lambda item: item[1]))


def _normalize_url(url):
    parsed = urllib.parse.urlsplit(url.strip())
    query = [
        (key, value)
        for key, value in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in {"fbclid", "gclid"}
    ]
    return urllib.parse.urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        parsed.path.rstrip("/"),
        urllib.parse.urlencode(query),
        "",
    ))


def parse_feed(xml_data, publisher, category):
    root = ET.fromstring(xml_data)
    entries = [
        element for element in root.iter()
        if _local_name(element.tag) in {"item", "entry"}
    ]
    articles = []
    for entry in entries:
        title = _child_text(entry, {"title"})
        link = _article_link(entry)
        if not title or not link or not _is_web_url(link):
            continue

        description = _child_text(entry, {"description", "summary", "encoded", "content"})
        published = _child_text(entry, {"pubdate", "published", "updated", "date"})
        articles.append({
            "title": title,
            "description": description,
            "summary": _extract_summary(description),
            "url": link,
            "imageUrl": _article_image(entry),
            "author": _child_text(entry, {"creator", "author"}),
            "publishedAt": _parse_date(published),
            "source": publisher,
            "category": category,
        })
    return articles


def fetch_feed(feed):
    publisher, category, url = feed
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "TheDailyBrief/1.0 (+https://github.com/)"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return parse_feed(response.read(), publisher, category)


def _article_score(article, interests, now):
    category = article["category"]
    score = 10 if category in interests else 0
    text = f'{article["title"]} {article["description"]}'.lower()
    score += sum(2 for word in KEYWORDS.get(category, set()) if word in text)
    published = article["publishedAt"]
    if published:
        age_hours = max((now - published).total_seconds() / 3600, 0)
        score += max(0, 24 - age_hours) / 24
    return score


def process_articles(articles, interests, now=None):
    now = now or datetime.now(timezone.utc)
    unique_articles = {}
    for article in articles:
        normalized_url = _normalize_url(article["url"])
        if not _is_web_url(normalized_url):
            continue
        article["url"] = normalized_url
        if article["category"] not in interests:
            continue
        existing = unique_articles.get(normalized_url)
        if existing is None or len(article["description"]) > len(existing["description"]):
            unique_articles[normalized_url] = article

    ranked = list(unique_articles.values())
    ranked.sort(
        key=lambda article: (
            _article_score(article, interests, now),
            article["publishedAt"] or datetime.min.replace(tzinfo=timezone.utc),
        ),
        reverse=True,
    )
    return ranked


def selected_interests():
    requested = os.environ.get("NEWS_INTERESTS", ",".join(CATEGORIES))
    interests = {
        category.strip().lower()
        for category in requested.split(",")
        if category.strip().lower() in CATEGORIES
    }
    if not interests:
        raise ValueError("NEWS_INTERESTS must contain at least one supported category.")
    return interests


def collect(feeds=FEEDS, interests=None):
    interests = interests or selected_interests()
    articles = []
    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(fetch_feed, feed): feed for feed in feeds}
        for future in concurrent.futures.as_completed(futures):
            feed = futures[future]
            try:
                articles.extend(future.result())
            except Exception as error:
                failures.append(f"{feed[0]} ({feed[2]}): {error}")
                LOGGER.warning("Feed failed: %s (%s): %s", feed[0], feed[2], error)

    if not articles:
        details = "; ".join(failures) if failures else "No articles were returned."
        raise RuntimeError(f"No RSS feeds could provide articles. {details}")

    ranked = process_articles(articles, interests)[:MAX_ARTICLES]
    if not ranked:
        raise RuntimeError(
            "RSS feeds returned articles, but none matched NEWS_INTERESTS."
        )
    return ranked, failures


def _write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as temporary:
        json.dump(payload, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    temporary_path.replace(path)


def write_edition(articles, failures, output_dir, now=None):
    now = now or datetime.now(timezone.utc)
    local_now = now.astimezone(LOCAL_TIMEZONE)
    edition_name = "morning" if local_now.hour < 15 else "evening"
    payload = {
        "generatedAt": now.isoformat(),
        "edition": edition_name,
        "date": local_now.date().isoformat(),
        "articleCount": len(articles),
        "collectionWarnings": failures,
        "articles": [
            {
                **article,
                "publishedAt": (
                    article["publishedAt"].isoformat() if article["publishedAt"] else None
                ),
            }
            for article in articles
        ],
    }
    output_dir = Path(output_dir)
    _write_json(output_dir / "latest.json", payload)
    _write_json(
        output_dir / "editions" / f'{payload["date"]}-{edition_name}.json',
        payload,
    )
    return payload


def main():
    parser = argparse.ArgumentParser(description="Collect and rank RSS news editions.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "public" / "data",
        help="Directory for latest.json and archived edition JSON files.",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    articles, failures = collect()
    payload = write_edition(articles, failures, args.output_dir)
    LOGGER.info(
        "Wrote %s %s edition with %d articles (%d feed warnings).",
        payload["date"],
        payload["edition"],
        payload["articleCount"],
        len(failures),
    )


if __name__ == "__main__":
    main()
