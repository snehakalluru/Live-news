# The Daily Brief

The Daily Brief is a responsive, static news website that delivers curated headlines twice a day. It collects stories from public RSS feeds, removes duplicate and low-value articles, ranks them by topic and freshness, creates short extractive summaries, and presents the results in a searchable React interface.

The project uses no paid news API, database, or hosted backend. Generated edition data is stored as JSON and served directly by the React application.

## Table of Contents

- [Problem Solved](#problem-solved)
- [Features](#features)
- [Architecture](#architecture)
- [News Collection Pipeline](#news-collection-pipeline)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Running the Project](#running-the-project)
- [Configuration](#configuration)
- [Automated Editions](#automated-editions)
- [Testing](#testing)
- [Production Build and Deployment](#production-build-and-deployment)
- [Data Format](#data-format)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)

## Problem Solved

News readers often need to scan multiple publisher websites and feeds to get a useful overview of the latest events. This project solves that problem by providing a single, lightweight briefing that:

- aggregates public RSS feeds from multiple publishers;
- organizes stories by general, world, business, technology, science, health, and sports topics;
- ranks recent and relevant stories ahead of older or unrelated content;
- removes duplicate stories, including links that differ because of tracking parameters;
- provides concise summaries generated locally with Python;
- works as a static website without a paid API or continuously running server.

## Features

- Responsive React news interface
- Topic filters for seven news categories
- Client-side search across headlines, summaries, descriptions, and publishers
- Morning and evening edition support
- Ranked RSS articles with source, author, publication date, and optional images
- Automatic refresh and loading, error, and no-results states
- Safe handling of invalid or unavailable feed items
- JSON output for a latest edition and timestamped edition archives
- GitHub Actions automation for scheduled updates

## Architecture

```text
Publisher RSS Feeds
        |
        v
Python RSS Collector
  - Concurrent feed downloads
  - RSS/Atom parsing
  - Summary extraction
  - URL normalization
  - Deduplication and ranking
        |
        v
public/data/latest.json
public/data/editions/<date>-<edition>.json
        |
        v
React Frontend
  - Category filtering
  - Search
  - News cards and status states
```

GitHub Actions runs the Python collector twice a day and commits the generated JSON into the repository. The React application reads `latest.json` at runtime, so a static hosting provider can deploy the site without a custom backend.

## News Collection Pipeline

1. **Fetch:** The collector reads publisher RSS/Atom feeds concurrently.
2. **Parse:** XML entries are converted into article objects containing title, link, description, summary, image, author, date, publisher, and category.
3. **Validate:** Article links must be valid HTTP or HTTPS URLs.
4. **Normalize:** Tracking parameters and URL fragments are removed so duplicate links can be identified.
5. **Filter:** Articles outside the selected `NEWS_INTERESTS` categories are excluded.
6. **Deduplicate:** Multiple links for the same story are merged; the entry with the longer description is retained.
7. **Rank:** Stories are scored using category interest, category keywords, and publication freshness.
8. **Summarize:** An extractive summary algorithm selects representative sentences from the feed description.
9. **Write:** The collector produces a latest edition and a dated morning/evening archive.

The default RSS sources include BBC News, The Guardian, and NPR. Each source is assigned a category for display and filtering.

## Project Structure

```text
Live-news-main/
|-- .github/workflows/daily-news.yml  # Scheduled RSS collection
|-- backend/
|   |-- rss_collector.py              # Feed parser and edition generator
|   `-- test_rss_collector.py         # Python pipeline tests
|-- public/
|   |-- data/
|   |   |-- latest.json               # Edition loaded by React
|   |   `-- editions/                 # Archived editions
|   `-- index.html
|-- src/
|   |-- App.js                        # Edition loading and filtering
|   |-- Navbar.jsx                    # Topic navigation and search
|   |-- News.jsx                      # Article grid
|   |-- Newsitems.jsx                 # Article card
|   `-- *.test.js                     # React tests
|-- package.json
`-- README.md
```

## Getting Started

### Prerequisites

- Node.js 16 or newer
- npm
- Python 3.10 or newer
- Internet access for RSS feeds

The Python collector uses only the standard library. It does not require `pip` dependencies.

### Installation

```bash
git clone https://github.com/snehakalluru/Live-news.git
cd Live-news
npm install
```

## Running the Project

### 1. Generate an edition

From the repository root:

```bash
python backend/rss_collector.py
```

This creates or updates:

- `public/data/latest.json`
- `public/data/editions/YYYY-MM-DD-morning.json`
- `public/data/editions/YYYY-MM-DD-evening.json`

The edition name is based on India Standard Time (`Asia/Kolkata`). The morning edition is used before 15:00; after that, the evening edition is used.

### 2. Start the React application

```bash
npm start
```

Open `http://localhost:3000`. The default React development port may change if that port is already occupied.

### Running frontend and collector together

Generate an edition first, then start React. Run the collector again whenever an updated feed snapshot is needed.

```bash
python backend/rss_collector.py
npm start
```

## Configuration

The collector supports topic selection through the `NEWS_INTERESTS` environment variable.

Supported values:

- `general`
- `world`
- `business`
- `technology`
- `science`
- `health`
- `sports`

Example:

```bash
# macOS/Linux
NEWS_INTERESTS=technology,business,science python backend/rss_collector.py
```

```powershell
# Windows PowerShell
$env:NEWS_INTERESTS="technology,business,science"
python backend/rss_collector.py
Remove-Item Env:NEWS_INTERESTS
```

If `NEWS_INTERESTS` is not set, all supported categories are included.

To change the number of stories, edition sources, ranking keywords, or output location, update `backend/rss_collector.py`.

## Automated Editions

The `.github/workflows/daily-news.yml` workflow updates editions at:

- 08:00 India Standard Time (02:30 UTC)
- 18:00 India Standard Time (12:30 UTC)

The workflow also supports manual execution through GitHub Actions' **Run workflow** button.

When run, it:

1. checks out the repository;
2. sets up Python 3.12;
3. selects all supported topics;
4. generates the latest and archived editions;
5. commits changes to `public/data`;
6. pushes only when the generated files have changed.

GitHub Actions is configured with `GITHUB_TOKEN` contents-write permission. Scheduled runs can occasionally begin later than their requested time.

## Testing

### React tests

```bash
npm test
```

For a single run instead of watch mode:

```bash
npm test -- --watchAll=false
```

### Python collector tests

```bash
python -m unittest discover -s backend -v
```

The Python tests cover RSS and Atom parsing, unsafe-link rejection, URL deduplication, interest filtering, edition generation, and the 60-article edition limit.

### Combined validation

```bash
python -m unittest discover -s backend -v
npm test -- --watchAll=false
npm run build
```

## Production Build and Deployment

Create an optimized production build:

```bash
npm run build
```

The output is generated in `build/`. Deploy that directory to a static host such as GitHub Pages, Netlify, or Vercel. Ensure `public/data/latest.json` and `public/data/editions/` are included in the build.

### Vercel

This repository includes `vercel.json` for a standard Create React App deployment. Deploy directly from the repository root:

1. Import the repository in Vercel.
2. Leave the framework preset as Create React App.
3. Leave the root directory empty.
4. Deploy.

Vercel uses `npm run build`, serves the generated `build/` directory, and routes non-data application URLs back to `index.html`. Requests for `/data/*` continue to serve the generated JSON files and are sent with `Cache-Control: no-store`.

If Vercel reports that `public/index.html` is missing, verify that **Root Directory** is not set to `public/` or another subdirectory and redeploy from the latest GitHub branch. The repository root must contain `package.json` and `public/index.html`.

### Netlify

The repository includes `public/_redirects`, which allows client routes to fall back to `index.html` on Netlify. Use these settings:

| Setting | Value |
|---|---|
| Base directory | Repository root |
| Build command | `npm run build` |
| Publish directory | `build` |

### GitHub Pages and subdirectory hosting

The package uses `"homepage": "."`, so generated asset URLs are relative. This makes the build suitable for hosting in a subdirectory. Commit the generated `build/` output only if your Pages workflow uses that directory directly.

## Data Format

`latest.json` contains edition metadata and a flat article array:

```json
{
  "generatedAt": "2026-12-09T05:39:24+00:00",
  "edition": "morning",
  "date": "2026-12-09",
  "articleCount": 60,
  "collectionWarnings": [],
  "articles": [
    {
      "title": "Example headline",
      "description": "Publisher-provided description",
      "summary": "Concise generated summary",
      "url": "https://example.com/story",
      "imageUrl": "https://example.com/story-image.jpg",
      "author": "Publisher author",
      "publishedAt": "2026-12-09T05:30:00+00:00",
      "source": "Example News",
      "category": "world"
    }
  ]
}
```

## Limitations

- RSS feeds may omit images, authors, full article text, or publication dates.
- Generated summaries are extractive and are not produced by a generative AI model.
- Ranking is based on simple category and keyword signals rather than semantic understanding.
- Feed availability and article freshness depend on external publishers.
- Search is performed locally in the browser and does not search archived editions.
- The system does not require or implement authentication, personalization, or persistent user accounts.
- GitHub-hosted scheduled workflows are best-effort and may have delayed execution.

## Future Improvements

- Add more publishers and independent RSS source validation
- Introduce source reliability and regional preference controls
- Improve duplicate detection using normalized titles and similarity matching
- Add semantic topic classification and better relevance ranking
- Support full-text article extraction and higher-quality summaries
- Add multi-language news ingestion and interface localization
- Add archive browsing and historical topic search
- Provide dark mode and improved accessibility preferences
- Add image fallbacks and resilient source health monitoring
- Cache feed responses and record collection metrics
- Add RSS feed health alerts and automated recovery logic
- Persist user topic preferences and saved articles
- Add pagination or incremental loading for larger editions
- Add automated deployment after generated editions are committed
- Replace local JSON storage with an API or database for larger-scale operation

## License

Add a license file before using or distributing this project as an open-source product.
