import { Component } from "react";

export default class Navbar extends Component {
  constructor(props) {
    super(props);
    this.state = { search: "" };
  }

  handleSubmit = (event) => {
    event.preventDefault();
    const search = this.state.search.trim();
    if (search) {
      this.props.onSearch(search);
    }
  };

  render() {
    const { categories, category, onCategoryChange } = this.props;

    return (
      <header className="site-header">
        <div className="header-inner">
          <a className="wordmark" href="./" aria-label="The Daily Brief home">
            <span className="wordmark-icon" aria-hidden="true">B</span>
            <span>THE DAILY <strong>BRIEF</strong></span>
          </a>
          <form className="search-form" role="search" onSubmit={this.handleSubmit}>
            <label className="visually-hidden" htmlFor="news-search">Search news</label>
            <input
              id="news-search"
              type="search"
              placeholder="Search stories..."
              value={this.state.search}
              onChange={(event) => this.setState({ search: event.target.value })}
            />
            <button type="submit" aria-label="Submit search">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="10.8" cy="10.8" r="6.8" />
                <path d="m16 16 5 5" />
              </svg>
            </button>
          </form>
        </div>
        <nav className="topic-nav" aria-label="News topics">
          <div className="topic-nav-inner">
            <span className="topic-label">TOPICS</span>
            {categories.map((item) => (
              <button
                className={`topic-button${category === item ? " active" : ""}`}
                key={item}
                onClick={() => onCategoryChange(item)}
                aria-pressed={category === item}
              >
                {item}
              </button>
            ))}
          </div>
        </nav>
      </header>
    );
  }
}
