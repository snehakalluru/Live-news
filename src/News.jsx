import { Component } from "react";
import Newsitems from "./Newsitems";

export default class News extends Component {
  render() {
    return (
      <section className="news-grid" aria-label="News articles">
        {this.props.articles.map((article, index) => (
          <Newsitems
            key={article.url || `${article.title}-${index}`}
            title={article.title}
            description={article.summary || article.description}
            imageUrl={article.imageUrl || article.urlToImage}
            linkUrl={article.url}
            author={article.author}
            date={article.publishedAt}
            source={article.source?.name || article.source}
          />
        ))}
      </section>
    );
  }
}
