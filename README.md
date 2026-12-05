# The Daily Brief

A responsive React news briefing built from public RSS feeds. A Python collector fetches publisher feeds, filters and deduplicates articles, ranks stories, and creates short extractive summaries. The generated JSON is served by the React site; no paid AI or NewsAPI key is required.

## Run locally

Install the frontend dependencies and start React:

```bash
npm install
npm start
```

Generate the latest edition and archive it under `public/data/editions/`:

```bash
python backend/rss_collector.py
```

Run the app tests and Python pipeline tests:

```bash
npm test
```

In another terminal, run the Python pipeline tests and production build:

```bash
python -m unittest discover -s backend -v
npm run build
```

The collector uses only the Python standard library. Set `NEWS_INTERESTS` to a comma-separated list of `general`, `world`, `business`, `technology`, `science`, `health`, and `sports` to customize relevance filtering. If unset, all categories are included.

## Scheduled editions

The GitHub Actions workflow runs at 8:00 AM and 6:00 PM India Standard Time (02:30 and 12:30 UTC). It writes `public/data/latest.json` and a dated morning/evening edition, then commits the generated files so a connected static host can deploy the updated briefing. Scheduled workflow runs are best-effort and may start later than the requested time. You can also start a run manually from the Actions tab.

The workflow uses GitHub Actions' automatically supplied `GITHUB_TOKEN` with contents write permission. No external API or email credentials are needed. Email delivery and a hosted backend are intentionally not part of this initial version.
