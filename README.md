# aribudiss.github.io

Writing portfolio of Ari Budi Santosa, crypto content strategist. Live at https://ari-writing-library.netlify.app/ (canonical) and https://aribudiss.github.io/

## Files

- `index.html` is the whole site. No build step is needed to serve it.
- `llms.txt` is a plain-text summary for AI agents. Keep it in step with the page.
- `og.png` is the link-preview image. `_tools/og-source.html` is its source.
- `robots.txt`, `sitemap.xml` for crawlers.

## Adding a piece or updating the chart

1. Add the piece to `index.html` (in its format group, with a `data-id`).
2. Add the same `id` to `_tools/pieces.json`.
3. To extend the Bitcoin line, append the new month to `_tools/btc-monthly.json` and set `fetched` to the new date.
4. Run `python _tools/build.py`. It rewrites the chart and the JSON-LD block in `index.html`.
5. Update the "Updated" dates in the top line and footer, and `llms.txt`.

Folders starting with `_` are not published by GitHub Pages.
