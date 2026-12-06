---
name: offline-artifact
description: Turn Markdown (with ```mermaid diagrams) or a hand-written page into one self-contained offline HTML file, then open it in the user's browser. No server, no account, no network. Any agent with Python 3 can use it. Use when a result reads better as a page than as terminal text, and especially right after a document with a Mermaid diagram is written (a shader-teardown, a brief, a report), so the user sees the diagram drawn instead of raw Mermaid. Also use when the user asks for an HTML page, a viewer, or to "open it" or "show it" in the browser.
---

# Offline artifact: Markdown or HTML → one file the user opens

A terminal shows Mermaid and tables as plain text. This skill turns them into **one HTML file** that holds everything it needs (CSS, script, the Mermaid renderer) and opens it in the default browser. The file works from `file://`, can be attached or mailed, and needs no network or hosting.

It is the offline counterpart of a hosted artifact. It uses the same rules for what a good page is, but it publishes nothing, so it fits any agent and any machine.

| Part | Role |
|---|---|
| `scripts/md2page.py` | Markdown → page. Headings, paragraphs, lists, tables, code, links, and ```` ```mermaid ```` blocks drawn as diagrams. Python 3, standard library only |
| `vendor/mermaid-11.17.2.min.js` | Pinned Mermaid UMD build (MIT, `vendor/mermaid-LICENSE.txt`). Inlined only into pages that contain a diagram, which adds about 3.5 MB |

## 1. From Markdown (the usual path)

```bash
python <skill>/scripts/md2page.py <file>.md --open            # writes <file>.html next to it, opens it
python <skill>/scripts/md2page.py <file>.md -o <out>.html      # choose the output path
python <skill>/scripts/md2page.py <file>.md --title "Water"    # override the title (default: first # heading)
python <skill>/scripts/md2page.py <file>.md --keep-order       # keep the first diagram where it is
```

What the page does with the Markdown:

- **Title strip:** the first `#` heading becomes the title, and the paragraphs before the first `##` heading become the summary under it. Put the one-line conclusion or header facts there.
- **Section links:** one row of links, one per `##` heading.
- **The first diagram is the page's picture:** it moves into the first screen together with its own `##` section, if that section is short. Use `--keep-order` to keep it in place.
- **Diagrams:** each one gets a bar showing its connection and group counts, a **Fit width / Actual size** toggle and **Copy Mermaid**. A wide graph opens at actual size and scrolls sideways when fitting it would make the labels unreadable. The colours follow the page in light and dark. If Mermaid can't parse a block, the page says so and shows the source.
- **Tables:** these scroll sideways if they're too wide. On a phone, a table with more than three columns stacks into labelled rows.
- **Code blocks:** each gets a **Copy** button.

Write the Markdown for a reader, not for the converter: conclusion first, each `##` heading stating its point, real tables. The converter handles the common GitHub-flavoured Markdown subset. Raw HTML in the Markdown is escaped, except `<br/>`.

After it runs, tell the user in one sentence what the page shows, and give the full path the script printed. `--open` uses the OS default browser. If that fails (no desktop, remote shell, WSL), give the path and suggest the user open it themselves.

## 2. A page with no Markdown source (hand-written HTML)

Write the page yourself when the content is interactive (a tool, a comparison with controls, a chart drawn from data) and Markdown can't express it. Use the same rules a hosted artifact follows, adapted for offline use:

**What a page is**
- One complete document starting with `<!DOCTYPE html>`, with a `<title>` (two to four words) and `<meta name="viewport" content="width=device-width, initial-scale=1">`.
- **Everything inline.** No CDN, no web fonts, no remote images: the page must work with the network off. Images are `data:` URIs or inline SVG. Fonts are system stacks (`system-ui, "Segoe UI", Roboto, sans-serif`; `ui-monospace, Consolas, monospace`).
- A library only if it does real work. Inline it from a pinned, vendored copy, like `vendor/` here, and escape `</script` inside it. Diagrams: inline SVG drawn by hand, or the vendored Mermaid.
- `fetch()` of sibling files fails from `file://` in most browsers. Embed data in the page (a JSON `<script type="application/json">` block) instead.
- Values from files or users are text, not markup: use `textContent`, or escape `& < > " '` before they go into an HTML string.

**Built not to break** (you may not see it)
- It works at 390 px wide, at about 700 px beside a chat, and on a laptop, with no sideways page scroll. Use a gutter of at least 16 px, `min-width:0` on grid and flex children, `minmax(0,1fr)` tracks, and `overflow-wrap:break-word` on text. Every table, code block and wide diagram sits in its own `overflow-x:auto` wrapper.
- Light and dark both read well: `color-scheme: light dark` and `light-dark()` colours, with an explicit body background.
- Wrap the script in `{ }`, put it last in `<body>`, declare before use, and keep fixed text in the HTML so one script error doesn't blank the page.
- Controls: 44 px targets, visible focus, stable ids. At most one purposeful motion, turned off under `prefers-reduced-motion`.

**Design** (in short)
- Write a five-line plan as a comment at the top of `<style>`: VOICE, IDEA, PICTURE, COLOUR and TYPE, LAYOUT.
- The first screen holds the title, the conclusion and **one large picture** that carries the subject. For a technical design, that picture is the diagram; for data, the chart; for a tool, the tool itself.
- Technical work with no look of its own uses this repo's datasheet style: a cobalt `#1240e0` title strip, white ground, ink `#101418`, pale `#eef2ff` zones, night `#0a0d18`. Prefer it so pages from this toolbox look like one family.
- Diagrams show the mechanism, not just its name: label every arrow with what flows along it, align to a grid, keep text 11–14 px, and put sentences in a caption below.
- Leave out filler, theme switches, emoji icons, tracked-capital eyebrows and purple gradients. Keep every fact the user supplied, shown once.

Write the file in one pass, look at it once if you can (see §3), fix once, open it.

## 3. Checking a page (optional, when a browser tool is available)

Headless browsers often block `file://`. Serve the folder on localhost (`python -m http.server 8765 --bind 127.0.0.1`), then load `http://127.0.0.1:8765/<file>.html`. Check that each diagram drew an `<svg>` and that there are no `.err` notes. Also check that `document.documentElement.scrollWidth` equals the viewport width at 390 px and at 1280 px. Stop the server afterwards.

## Rules

- **Offline means offline:** nothing in the page may load from the network.
- Write the page next to its source, or to a path the user names. Don't write into a project the user hasn't okayed writing to. A `.html` file inside a Unity `Assets/` folder gets a `.meta` and imports as a TextAsset; that's harmless, but say so the first time.
- The page shows what the source says. Don't add facts, numbers or claims that aren't in it.
- Opening a browser is the only side effect. Don't upload or publish the page anywhere unless the user asks.
