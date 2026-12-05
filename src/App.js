import React, { Component } from "react";
import Navbar from "./Navbar";
import News from "./News";
import "./App.css";

const categories = ["general", "world", "business", "technology", "science", "health", "sports"];

export default class App extends Component {
  constructor(props) {
    super(props);
    this.state = {
      articles: [],
      category: "general",
      error: null,
      loading: true,
      query: "",
      updatedAt: null,
      edition: null,
    };
    this.requestId = 0;
  }

  componentDidMount() {
    this.loadEdition();
  }

  componentWillUnmount() {
    this.requestId += 1;
  }

  loadEdition = async () => {
    const requestId = ++this.requestId;
    this.setState({ error: null, loading: true });

    try {
      const response = await fetch(`${process.env.PUBLIC_URL || ""}/data/latest.json`, {
        cache: "no-store",
      });
      if (!response.ok) {
        throw new Error("The latest edition is not available yet. Run the RSS collector and try again.");
      }

      const edition = await response.json();
      if (!Array.isArray(edition.articles)) {
        throw new Error("The latest edition has an invalid format.");
      }

      if (requestId === this.requestId) {
        this.setState({
          articles: edition.articles,
          edition: edition.edition || null,
          error: null,
          loading: false,
          updatedAt: edition.generatedAt ? new Date(edition.generatedAt) : null,
        });
      }
    } catch (error) {
      if (requestId === this.requestId) {
        this.setState({
          articles: [],
          error: error.message || "Unable to load the latest edition.",
          loading: false,
        });
      }
    }
  };

  handleSearch = (query) => {
    this.setState({ category: "general", query });
  };

  handleCategoryChange = (category) => {
    this.setState({ category, query: "" });
  };

  render() {
    const { articles, category, edition, error, loading, query, updatedAt } = this.state;
    const normalizedQuery = query.trim().toLowerCase();
    const visibleArticles = articles.filter((article) => {
      const matchesCategory = category === "general" || article.category === category;
      const searchableText = [
        article.title,
        article.description,
        article.summary,
        article.source,
      ].filter(Boolean).join(" ").toLowerCase();
      return matchesCategory && (!normalizedQuery || searchableText.includes(normalizedQuery));
    });

    return (
      <div className="app-shell">
        <Navbar
          categories={categories}
          category={category}
          onCategoryChange={this.handleCategoryChange}
          onSearch={this.handleSearch}
        />

        <main className="page-content">
          <section className="lead-section" aria-labelledby="page-title">
            <div>
              <p className="eyebrow">YOUR WORLD, IN THE KNOW</p>
              <h1 id="page-title">
                {query
                  ? `Results for “${query}”`
                  : category === "general"
                    ? "The latest stories"
                    : `${category[0].toUpperCase()}${category.slice(1)} stories`}
              </h1>
              <p className="lead-copy">
                Curated headlines and concise summaries, updated twice daily.
              </p>
            </div>
            <div className="feed-meta">
              <span className="live-indicator" aria-hidden="true" />
              <span>{edition ? `${edition} edition` : "Latest edition"}</span>
              {updatedAt && !Number.isNaN(updatedAt.getTime()) && (
                <span className="updated-time">
                  {updatedAt.toLocaleString([], {
                    month: "short",
                    day: "numeric",
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </span>
              )}
              <button
                className="refresh-button"
                onClick={this.loadEdition}
                disabled={loading}
                aria-label="Refresh edition"
              >
                ↻
              </button>
            </div>
          </section>

          {loading ? (
            <div className="status-panel" role="status">
              <span className="loading-spinner" aria-hidden="true" />
              <p>Loading the latest edition…</p>
            </div>
          ) : error ? (
            <div className="status-panel error-panel" role="alert">
              <h2>News is unavailable right now</h2>
              <p>{error}</p>
              <button className="button button-dark" onClick={this.loadEdition}>
                Try again
              </button>
            </div>
          ) : visibleArticles.length ? (
            <News articles={visibleArticles} />
          ) : (
            <div className="status-panel">
              <h2>No stories found</h2>
              <p>Try another search or choose a different topic.</p>
            </div>
          )}
        </main>
        <footer className="site-footer">
          <span>THE DAILY BRIEF</span>
          <span>Independent perspective. Informed every day.</span>
        </footer>
      </div>
    );
  }
}
