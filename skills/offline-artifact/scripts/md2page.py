#!/usr/bin/env python3
"""Markdown (with ```mermaid blocks) -> one self-contained offline HTML page, optionally opened in the browser.

Standard library only. The page needs no network: CSS, script and (when the document has a Mermaid block)
the vendored Mermaid build are inlined, so it opens from file:// on any machine and can be mailed or attached.

    python md2page.py Water.teardown.md                 # writes Water.teardown.html next to it
    python md2page.py Water.teardown.md --open          # ...and opens it in the default browser
    python md2page.py notes.md -o out/notes.html --title "Notes"
"""
import argparse
import html
import pathlib
import re
import sys
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
MERMAID = HERE.parent / "vendor" / "mermaid-11.17.2.min.js"


# ---------------------------------------------------------------- inline markdown
def slug(text, seen):
    s = re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", text).lower()).strip("-") or "section"
    base, n = s, 2
    while s in seen:
        s, n = f"{base}-{n}", n + 1
    seen.add(s)
    return s


def inline(text):
    """Escape, then apply code spans, links, bold, italics. Code spans are protected from the rest."""
    codes = []

    def keep(m):
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"&lt;br\s*/?&gt;", "<br>", text)

    def link(m):
        label, url = m.group(1), m.group(2).strip()
        if not re.match(r"^(https?:|mailto:|#|\.{0,2}/|[\w.-]+(/|\.))", url):
            return m.group(0)
        return f'<a href="{html.escape(url, quote=True)}">{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"&lt;(https?://[^\s&]+)&gt;", lambda m: f'<a href="{m.group(1)}">{m.group(1)}</a>', text)
    text = re.sub(r'(?<!["=>])\b(https?://[^\s<]+[^\s<.,;:)])', r'<a href="\1">\1</a>', text)  # bare URLs
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


# ---------------------------------------------------------------- block markdown
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells, cur, tick = [], "", False
    for ch in line:  # a | inside `code` is not a cell break
        if ch == "`":
            tick = not tick
        if ch == "|" and not tick:
            cells.append(cur)
            cur = ""
        else:
            cur += ch
    cells.append(cur)
    return [c.strip().replace("\\|", "|") for c in cells]


def parse_list(lines, i):
    """Parse a (possibly nested) list starting at lines[i]. Returns (html, next_index)."""
    m = LIST_RE.match(lines[i])
    indent, ordered = len(m.group(1)), m.group(2)[0].isdigit()
    tag = "ol" if ordered else "ul"
    start = ""
    if ordered and int(re.match(r"\d+", m.group(2)).group()) != 1:
        start = f' start="{int(re.match(r"[0-9]+", m.group(2)).group())}"'
    items = []
    while i < len(lines):
        m = LIST_RE.match(lines[i])
        if m and len(m.group(1)) == indent:
            items.append([m.group(3)])
            i += 1
        elif m and len(m.group(1)) > indent:
            sub, i = parse_list(lines, i)
            items[-1].append(sub)
        elif lines[i].strip() and not m and items and (lines[i].startswith(" " * (indent + 2)) or lines[i].startswith("\t")):
            items[-1][0] += " " + lines[i].strip()  # wrapped continuation line
            i += 1
        else:
            break
    body = "".join(f"<li>{inline(it[0])}{''.join(it[1:])}</li>" for it in items)
    return f"<{tag}{start}>{body}</{tag}>", i


def parse(md):
    lines = md.replace("\r\n", "\n").split("\n")
    out, title, toc, seen, diagrams = [], None, [], set(), 0
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        fence = re.match(r"^(\s*)(`{3,}|~{3,})\s*([\w+-]*)", line)
        if fence:
            mark, lang = fence.group(2), fence.group(3).lower()
            body, i = [], i + 1
            while i < len(lines) and not lines[i].strip().startswith(mark):
                body.append(lines[i])
                i += 1
            i += 1
            src = "\n".join(body)
            if lang == "mermaid":
                diagrams += 1
                edges = len(re.findall(r"--+>|==+>|-\.+->", src))
                groups = len(re.findall(r"^\s*subgraph\b", src, re.M))
                meta = " · ".join(x for x in (f"{edges} connections" if edges else "",
                                              f"{groups} groups" if groups else "") if x)
                out.append(
                    f'<figure class="dia" id="diagram-{diagrams}"><div class="bar"><span>Diagram {diagrams}'
                    f'{" · " + meta if meta else ""}</span><span class="acts">'
                    f'<button type="button" data-act="fit">Actual size</button>'
                    f'<button type="button" data-act="copy">Copy Mermaid</button></span></div>'
                    f'<div class="scroll"><pre class="mermaid">{html.escape(src)}</pre></div>'
                    f'<textarea hidden>{html.escape(src)}</textarea></figure>')
            else:
                out.append(f'<div class="code"><div class="bar"><span>{html.escape(lang or "text")}</span>'
                           f'<span class="acts"><button type="button" data-act="copy">Copy</button></span></div>'
                           f'<pre><code>{html.escape(src)}</code></pre><textarea hidden>{html.escape(src)}</textarea></div>')
            continue
        h = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", s)
        if h:
            level, text = len(h.group(1)), h.group(2)
            if level == 1 and title is None:
                title = text
                i += 1
                continue
            hid = slug(text, seen)
            if level == 2:
                toc.append((hid, re.sub(r"<[^>]+>", "", inline(text))))
            out.append(f'<h{level} id="{hid}">{inline(text)}</h{level}>')
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            out.append("<hr>")
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            head = split_row(lines[i])
            aligns = ["right" if c.endswith(":") and not c.startswith(":") else "center" if c.startswith(":") and c.endswith(":") else ""
                      for c in split_row(lines[i + 1])]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            al = lambda k: f' style="text-align:{aligns[k]}"' if k < len(aligns) and aligns[k] else ""
            th = "".join(f"<th{al(k)}>{inline(c)}</th>" for k, c in enumerate(head))
            trs = "".join("<tr>" + "".join(f'<td data-l="{html.escape(head[k] if k < len(head) else "", quote=True)}"{al(k)}>{inline(c)}</td>'
                                           for k, c in enumerate(r)) + "</tr>" for r in rows)
            cls = "stack" if len(head) > 3 else ""
            out.append(f'<div class="scroll"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
            continue
        if LIST_RE.match(line):
            block, i = parse_list(lines, i)
            out.append(block)
            continue
        if s.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
            continue
        # paragraph; always take the current line, so a line no other handler accepted
        # (e.g. "| text" with no table separator under it) can't stall the parser
        para = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not LIST_RE.match(lines[i]) \
                and not re.match(r"^(#{1,6}\s|```|~~~|>|\|)", lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return title, out, toc, diagrams


# ---------------------------------------------------------------- page
CSS = """/* VOICE work: a technical reference people learn from and come back to
   IDEA an engineering datasheet: a cobalt title strip, exact panels, one baseline
   PICTURE the first diagram, full width under the title strip
   COLOUR white ground, ink #101418, cobalt #1240e0 strip and accents, pale #eef2ff zones; night #0a0d18
   TYPE system UI stack for everything (offline: no web fonts), monospace for code and pins
   LAYOUT title strip, section links, diagram at full width, then text in one 72ch column with wide tables */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0a0d18);--ink:light-dark(#101418,#e6e9f2);--mute:light-dark(#4a5263,#9aa3b8);--rule:light-dark(#d9deea,#262c40);--zone:light-dark(#eef2ff,#121831);--acc:light-dark(#1240e0,#7d9bff);--strip:#1240e0;--stripink:#ffffff}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:16px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,3.5vw,48px);padding-left:max(5vw,16px);padding-right:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
header{background:var(--strip);color:var(--stripink)}
header h1{margin:0;font-size:clamp(30px,4.2vw,46px);line-height:1.08;letter-spacing:-.02em;text-wrap:balance;max-width:34ch}
header .lede{margin:14px 0 0;max-width:90ch;font-size:15px;opacity:.92}
header .lede code{background:rgba(255,255,255,.16);color:inherit}
header a{color:inherit}
nav{border-bottom:1px solid var(--rule);background:var(--bg)}
nav .wrap{display:flex;gap:4px 22px;flex-wrap:wrap;padding-block:10px}
nav a{color:var(--mute);text-decoration:none;font-size:14px;padding:6px 0}
nav a:hover,nav a:focus-visible{color:var(--acc)}
main .wrap>*{max-width:76ch}
main .wrap>.dia,main .wrap>.scroll,main .wrap>.code{max-width:none}
h2{font-size:26px;line-height:1.2;letter-spacing:-.01em;margin:44px 0 12px;padding-top:14px;border-top:2px solid var(--ink)}
main .wrap>h2:first-child{margin-top:0}
h3{font-size:19px;margin:28px 0 8px}
h4,h5,h6{font-size:16px;margin:22px 0 6px}
p,ul,ol{margin:0 0 14px}
p,li,td,th,blockquote,.lede{overflow-wrap:break-word}
li{margin:4px 0}
li>ul,li>ol{margin:4px 0}
a{color:var(--acc)}
code{font:14px/1.5 ui-monospace,"Cascadia Code",Consolas,Menlo,monospace;background:var(--zone);padding:1px 5px;border-radius:3px;overflow-wrap:anywhere}
blockquote{margin:0 0 14px;padding:10px 16px;border-left:3px solid var(--acc);background:var(--zone)}
hr{border:0;border-top:1px solid var(--rule);margin:28px 0}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px;margin:4px 0 18px}
th{text-align:left;font-weight:600;border-bottom:2px solid var(--ink);padding:8px 10px 6px;vertical-align:bottom}
td{border-bottom:1px solid var(--rule);padding:7px 10px;vertical-align:top}
tbody tr:hover{background:var(--zone)}
.bar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:8px 12px;border-bottom:1px solid var(--rule);font-size:13px;color:var(--mute)}
.acts{display:flex;gap:8px;flex-wrap:wrap}
button{font:inherit;font-size:13px;color:var(--ink);background:var(--bg);border:1px solid var(--rule);border-radius:4px;min-height:36px;padding:0 12px;cursor:pointer}
button:hover{border-color:var(--acc);color:var(--acc)}
button:focus-visible,a:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.dia{margin:8px 0 26px;border:1px solid var(--rule);background:var(--zone);overflow:hidden}
.dia .scroll{padding:16px}
.dia pre.mermaid{margin:0;background:none;text-align:center;white-space:pre;color:var(--mute);font:13px/1.45 ui-monospace,Consolas,monospace}
.dia pre.mermaid[data-processed]{white-space:normal;color:inherit;font:inherit}
.dia.fitw svg{max-width:100%!important;height:auto}
.dia .err{color:#c0392b;font-size:14px;margin:0 0 10px}
.code{margin:8px 0 18px;border:1px solid var(--rule)}
.code pre{margin:0;padding:14px;overflow-x:auto;background:var(--zone)}
.code pre code{background:none;padding:0;overflow-wrap:normal;white-space:pre}
footer{color:var(--mute);font-size:13px;border-top:1px solid var(--rule)}
@media(max-width:600px){table{font-size:13px}th,td{padding:6px 4px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px;border-bottom:1px solid var(--rule)}.stack td{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--mute);text-align:left}.stack td:empty{display:none}}
@media(prefers-reduced-motion:no-preference){.dia svg{animation:in .35s ease-out}@keyframes in{from{opacity:0;transform:translateY(6px)}}}
"""

JS = """{
const root=document.documentElement;
const dark=()=>root.dataset.theme?root.dataset.theme==='dark':matchMedia('(prefers-color-scheme: dark)').matches;
const copy=async(text,btn)=>{const old=btn.textContent;try{await navigator.clipboard.writeText(text)}catch(e){const t=document.createElement('textarea');t.value=text;document.body.appendChild(t);t.select();try{document.execCommand('copy')}catch(_){}t.remove()}btn.textContent='Copied';setTimeout(()=>{btn.textContent=old},1400)};
document.addEventListener('click',e=>{const b=e.target.closest('button[data-act]');if(!b)return;const box=b.closest('.dia,.code');
 if(b.dataset.act==='copy')copy(box.querySelector('textarea').value,b);
 if(b.dataset.act==='fit'){const on=box.classList.toggle('fitw');b.textContent=on?'Actual size':'Fit width'}});
if(window.mermaid){
 const d=dark();
 const tv=d?{background:'#121831',primaryColor:'#0a0d18',primaryTextColor:'#e6e9f2',primaryBorderColor:'#7d9bff',lineColor:'#9aa3b8',secondaryColor:'#1a2142',tertiaryColor:'#121831',clusterBkg:'#161d3a',clusterBorder:'#3a4568',edgeLabelBackground:'#121831',titleColor:'#e6e9f2'}
  :{background:'#eef2ff',primaryColor:'#ffffff',primaryTextColor:'#101418',primaryBorderColor:'#1240e0',lineColor:'#4a5263',secondaryColor:'#e3e9ff',tertiaryColor:'#ffffff',clusterBkg:'#f7f9ff',clusterBorder:'#b9c6f2',edgeLabelBackground:'#eef2ff',titleColor:'#101418'};
 mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'base',themeVariables:Object.assign({fontFamily:'system-ui,-apple-system,"Segoe UI",Roboto,sans-serif',fontSize:'14px',darkMode:d},tv),flowchart:{htmlLabels:true,useMaxWidth:false,curve:'basis'}});
 mermaid.run({querySelector:'pre.mermaid',suppressErrors:true}).then(()=>{
  document.querySelectorAll('.dia').forEach(box=>{const svg=box.querySelector('svg'),sc=box.querySelector('.scroll'),b=box.querySelector('[data-act=fit]');if(!svg)return;
   const fit=sc.clientWidth/(svg.viewBox.baseVal.width||svg.getBBox().width)>=.6;box.classList.toggle('fitw',fit);b.textContent=fit?'Actual size':'Fit width'});
  document.querySelectorAll('pre.mermaid').forEach(p=>{if(!p.querySelector('svg')){const m=document.createElement('p');m.className='err';m.textContent='This diagram could not be drawn; its Mermaid source is shown instead.';p.before(m);p.removeAttribute('data-processed');p.textContent=p.closest('.dia').querySelector('textarea').value}});
 });
}
}"""


def build(md, title_override=None, source_name="", hoist=True):
    title, blocks, toc, diagrams = parse(md)
    title = title_override or (re.sub(r"[`*_]", "", title) if title else pathlib.Path(source_name).stem or "Document")
    # leading paragraphs before the first heading/figure become the strip's lede
    lede = []
    while blocks and blocks[0].startswith("<p>"):
        lede.append(blocks.pop(0)[3:-4])
    # the first diagram is the page's picture: lift it (with its own short section) into the first screen
    fig = next((k for k, b in enumerate(blocks) if b.startswith('<figure class="dia"')), None)
    if hoist and fig:
        s = max((k for k in range(fig) if blocks[k].startswith("<h2 ")), default=None)
        e = next((k for k in range(fig + 1, len(blocks)) if blocks[k].startswith("<h2 ")), len(blocks))
        if s is not None and e - s <= 6:
            blocks = blocks[s:e] + blocks[:s] + blocks[e:]
        else:
            blocks.insert(0, blocks.pop(fig))
    toc = [(m.group(1), re.sub(r"<[^>]+>", "", m.group(2)))
           for m in (re.match(r'<h2 id="([^"]+)">(.*)</h2>$', b) for b in blocks) if m]
    nav = "".join(f'<a href="#{hid}">{txt}</a>' for hid, txt in toc)
    lib = ""
    if diagrams:
        if not MERMAID.exists():
            sys.exit(f"missing {MERMAID}: the vendored Mermaid build is needed for diagrams")
        js = MERMAID.read_text(encoding="utf-8").replace("</script", "<\\/script")
        lib = f"<script>{js}</script>\n"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="offline-artifact md2page.py">
<title>{html.escape(title)}</title>
<style>
{CSS}</style>
</head>
<body>
<header class="band"><div class="wrap"><h1>{inline(title)}</h1>{''.join(f'<p class="lede">{p}</p>' for p in lede)}</div></header>
{f'<nav aria-label="Sections"><div class="wrap" style="padding-left:max(5vw,16px);padding-right:max(5vw,16px);max-width:none">{nav}</div></nav>' if nav else ''}
<main class="band"><div class="wrap">
{chr(10).join(blocks)}
</div></main>
<footer class="band"><div class="wrap">Offline page generated from {html.escape(source_name or 'Markdown')}. Opens without a network connection.</div></footer>
{lib}<script>{JS}</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="Markdown file (use - for stdin)")
    ap.add_argument("-o", "--out", help="output .html (default: next to the input, same name)")
    ap.add_argument("--title", help="page title (default: the first # heading)")
    ap.add_argument("--open", action="store_true", help="open the page in the default browser")
    ap.add_argument("--keep-order", action="store_true", help="don't lift the first diagram into the first screen")
    a = ap.parse_args()
    if a.input == "-":
        md, name = sys.stdin.read(), "stdin"
        out = pathlib.Path(a.out or "page.html")
    else:
        src = pathlib.Path(a.input)
        md, name = src.read_text(encoding="utf-8"), src.name
        out = pathlib.Path(a.out) if a.out else src.with_suffix(".html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(md, a.title, name, hoist=not a.keep_order), encoding="utf-8", newline="\n")
    out = out.resolve()
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")
    if a.open:
        webbrowser.open(out.as_uri())


if __name__ == "__main__":
    main()
