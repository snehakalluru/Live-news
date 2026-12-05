import { Component } from "react";
import PropTypes from "prop-types";

const truncate = (text, length) =>
  text && text.length > length ? `${text.slice(0, length).trimEnd()}…` : text;

export default class Newsitems extends Component {
  render() {
    const { title, description, imageUrl, linkUrl, author, date, source } = this.props;
    const publishedDate = date && !Number.isNaN(Date.parse(date))
      ? new Date(date).toLocaleDateString(undefined, {
          year: "numeric",
          month: "short",
          day: "numeric",
        })
      : "Date unavailable";

    return (
      <article className="news-card">
        <a className="card-image-link" href={linkUrl} target="_blank" rel="noreferrer">
          {imageUrl ? (
            <img className="card-image" src={imageUrl} alt="" loading="lazy" />
          ) : (
            <div className="image-placeholder" aria-hidden="true">
              <span>THE DAILY BRIEF</span>
            </div>
          )}
          {source && <span className="source-tag">{source}</span>}
        </a>
        <div className="card-content">
          <h2 className="card-title">
            <a href={linkUrl} target="_blank" rel="noreferrer">
              {truncate(title, 105) || "Untitled story"}
            </a>
          </h2>
          <p className="card-description">
            {truncate(description, 150) || "Open this story to read the latest details."}
          </p>
          <div className="card-footer">
            <span>{author || "News desk"}</span>
            <time dateTime={date || undefined}>{publishedDate}</time>
          </div>
        </div>
      </article>
    );
  }
}

Newsitems.propTypes = {
  title: PropTypes.string,
  description: PropTypes.string,
  imageUrl: PropTypes.string,
  linkUrl: PropTypes.string.isRequired,
  author: PropTypes.string,
  date: PropTypes.string,
  source: PropTypes.string,
};
