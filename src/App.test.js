import { fireEvent, render, screen } from "@testing-library/react";
import App from "./App";

const originalFetch = global.fetch;
const edition = {
  edition: "morning",
  generatedAt: "2026-01-02T10:00:00Z",
  articles: [
    {
      title: "New research explores cleaner energy",
      summary: "Researchers report progress on clean energy.",
      description: "Researchers report progress on clean energy.",
      url: "https://example.com/energy",
      imageUrl: null,
      author: "News desk",
      publishedAt: "2026-01-02T09:30:00Z",
      source: "Example News",
      category: "technology",
    },
    {
      title: "World leaders meet for regional talks",
      summary: "Leaders discussed regional cooperation.",
      description: "Leaders discussed regional cooperation.",
      url: "https://example.com/world",
      imageUrl: null,
      author: "Staff",
      publishedAt: "2026-01-02T09:00:00Z",
      source: "Global News",
      category: "world",
    },
  ],
};

afterEach(() => {
  global.fetch = originalFetch;
});

test("loads and displays an edition from the local JSON feed", async () => {
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    json: async () => edition,
  });

  render(<App />);

  expect(
    await screen.findByRole("heading", { name: "New research explores cleaner energy" })
  ).toBeInTheDocument();
  expect(screen.getByText("Example News")).toBeInTheDocument();
  expect(global.fetch).toHaveBeenCalledWith("/data/latest.json", { cache: "no-store" });
});

test("filters stories by topic and search query", async () => {
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    json: async () => edition,
  });

  render(<App />);
  await screen.findByRole("heading", { name: "New research explores cleaner energy" });

  fireEvent.click(screen.getByRole("button", { name: "world" }));
  expect(screen.getByRole("heading", { name: "World stories" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "World leaders meet for regional talks" })).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "New research explores cleaner energy" })).not.toBeInTheDocument();

  const search = screen.getByRole("searchbox", { name: "Search news" });
  fireEvent.change(search, {
    target: { value: "clean energy" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Submit search" }));
  expect(screen.getByRole("heading", { name: "New research explores cleaner energy" })).toBeInTheDocument();

  fireEvent.change(search, {
    target: { value: "nonexistent" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Submit search" }));
  expect(screen.getByText("No stories found")).toBeInTheDocument();
});

test("shows an actionable error when no edition is available", async () => {
  global.fetch = jest.fn().mockResolvedValue({ ok: false });

  render(<App />);

  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent("Run the RSS collector and try again");
});
