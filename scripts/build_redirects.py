#!/usr/bin/env python3
"""Build GitHub Pages redirect stubs that point every old HTML path at the new host.

GitHub Pages cannot send HTTP 301s, so each page is a meta-refresh + canonical +
JS replace. Run this after scripts/build.py, which writes the real site to dist/.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = json.loads((ROOT / "site.json").read_text())
NEW = SITE["base_url"].rstrip("/")
DIST = ROOT / "dist"
OUT = ROOT / "pages-dist"

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Moved to GTMStack Tracker</title>
  <meta http-equiv="refresh" content="0; url={url}">
  <link rel="canonical" href="{url}">
  <meta name="robots" content="noindex, follow">
  <script>location.replace({url_js});</script>
</head>
<body>
  <p>This page has moved to <a href="{url}">{url}</a>.</p>
</body>
</html>
"""

# GitHub Pages 404.html catches unknown paths. Map /gtmstack-tracker/... to the new host.
NOT_FOUND = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Moved to GTMStack Tracker</title>
  <meta name="robots" content="noindex, follow">
  <script>
    (function () {{
      var prefix = "/gtmstack-tracker";
      var path = location.pathname;
      if (path === prefix || path.indexOf(prefix + "/") === 0) {{
        path = path.slice(prefix.length) || "/";
      }}
      location.replace({json.dumps(NEW)} + path + location.search + location.hash);
    }})();
  </script>
</head>
<body>
  <p>This site has moved to <a href="{NEW}/">{NEW}/</a>.</p>
</body>
</html>
"""


def page_url(rel: Path) -> str:
    parts = rel.as_posix()
    if rel.name == "index.html":
        parent = "" if rel.parent == Path(".") else rel.parent.as_posix()
        path = "/" if not parent else f"/{parent}/"
    else:
        path = f"/{parts}"
    return NEW + path


def main() -> None:
    if not DIST.exists():
        raise SystemExit("dist/ is missing; run scripts/build.py first")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    for src in DIST.rglob("*.html"):
        rel = src.relative_to(DIST)
        url = page_url(rel)
        dest = OUT / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(PAGE.format(url=url, url_js=json.dumps(url)), encoding="utf-8")

    # Catch-all for paths that were never built into a stub.
    (OUT / "404.html").write_text(NOT_FOUND, encoding="utf-8")

    # Verification file must stay on the old host so Search Console keeps working.
    for ver in DIST.glob("google*.html"):
        shutil.copy2(ver, OUT / ver.name)

    # Point crawlers at the new sitemap. Copy the built sitemaps (already new-host locs).
    robots = (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {NEW}/sitemap.xml\n"
        f"Sitemap: {NEW}/sitemap-index.xml\n"
    )
    (OUT / "robots.txt").write_text(robots, encoding="utf-8")
    for name in ("sitemap.xml", "sitemap-index.xml"):
        src = DIST / name
        if src.exists():
            shutil.copy2(src, OUT / name)

    # RSS: keep a parseable feed whose channel link is the new URL.
    feed_src = DIST / "changes" / "feed.xml"
    if feed_src.exists():
        dest = OUT / "changes" / "feed.xml"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(feed_src.read_text(encoding="utf-8"), encoding="utf-8")

    pages = len(list(OUT.rglob("*.html")))
    print(f"Wrote {pages} GitHub Pages redirect files to {OUT}")


if __name__ == "__main__":
    main()
