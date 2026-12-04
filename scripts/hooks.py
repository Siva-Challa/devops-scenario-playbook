"""MkDocs hooks.

1. Point the "edit this page" button at the real file in the repo.
   docs/index.md is a copy of README.md, and each topic's index.md is
   generated, so they have no file of their own to edit on GitHub.
2. Add Open Graph / Twitter meta tags, so links shared on LinkedIn, Slack,
   X, etc. show a clean title and description (not "Title ¶").
"""

import html
import re


def on_files(files, config):
    for f in files:
        if f.src_uri == "index.md":
            f.edit_uri = "README.md"
        elif f.src_uri.endswith("/index.md"):
            f.edit_uri = None  # generated page: hide the edit button
    return files


def _description(markdown: str, fallback: str) -> str:
    """Use the scenario text (the quote under '🧩 Scenario') as the description."""
    m = re.search(r"##\s*🧩 Scenario\s*\n+>\s*(.+)", markdown)
    text = m.group(1) if m else fallback
    text = re.sub(r"[*`_]", "", text).strip()
    return text[:200] + ("…" if len(text) > 200 else "")


def on_post_page(output, page, config):
    site_name = config.get("site_name", "")
    is_home = page.is_homepage
    title = site_name if is_home else f"{page.title} | {site_name}"
    desc = _description(page.markdown or "", config.get("site_description", "")) \
        if not is_home else config.get("site_description", "")
    url = page.canonical_url or config.get("site_url", "")

    tags = {
        "og:type": "website" if is_home else "article",
        "og:site_name": site_name,
        "og:title": title,
        "og:description": desc,
        "og:url": url,
    }
    meta = "".join(
        f'<meta property="{k}" content="{html.escape(v or "", quote=True)}">' for k, v in tags.items()
    )
    meta += (
        '<meta name="twitter:card" content="summary">'
        f'<meta name="twitter:title" content="{html.escape(title, quote=True)}">'
        f'<meta name="twitter:description" content="{html.escape(desc or "", quote=True)}">'
    )
    return output.replace("</head>", meta + "</head>", 1)
