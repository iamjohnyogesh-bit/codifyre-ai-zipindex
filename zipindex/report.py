"""Render an archive index as text, JSON, markdown or a single-file HTML dashboard."""

from __future__ import annotations

import datetime as dt
import html
import json
from typing import List, Optional, Sequence

from . import __version__
from .index import Index, human_bytes

_CSS = """
*{box-sizing:border-box}
body{margin:0}
.brand{display:flex;align-items:center;gap:12px}
.logo{display:flex;align-items:center;justify-content:center}
.spacer{flex:1}
.toggle{font-family:inherit}
.scroll{overflow-x:auto}
table{width:100%}
th,td{text-align:left}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.num{font-variant-numeric:tabular-nums}

/* ---- Codifyre AI · craft pass ---------------------------------------------
   Light-first craft layer. Off-white canvas, flat white surfaces with no
   border and no shadow (separation is the surface step alone), one accent,
   Geist type with tracking that tightens as size grows, a 4/8/16/24/32/48
   spacing rhythm, pill controls, tabular numerals, visible focus.
   Codifyre name, logo and data stay as they are; only the craft changes.
   Appended after each dashboard's own CSS so it wins on equal specificity.
   -------------------------------------------------------------------------- */
:root{
  color-scheme:light;
  --canvas:#f6f6f4; --surface:#ffffff; --fill:#f0f0ee;
  --text:#0e0e0e; --secondary:#6b6b6b; --border:#e4e4e2;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.18);
  --ok:#1a7f37; --warn:#9a6700; --bad:#c02b1d;
  /* aliases: the dashboard CSS and markup already speak these names */
  --bg:var(--canvas); --panel:var(--surface); --panel2:var(--fill); --panel-2:var(--fill);
  --border-subtle:var(--border); --muted:var(--secondary);
  --high:#c02b1d; --medium:#9a6700; --low:#6b6b6b;
  --brand:var(--accent); --brand-2:var(--accent);
  --radius-card:24px; --radius-pill:999px; --radius-sm:12px;
  --space-1:4px; --space-2:8px; --space-3:16px; --space-4:24px; --space-5:32px; --space-6:48px;
  --shadow:none;
  --font-sans:"Geist",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
body.dark{
  color-scheme:dark;
  --canvas:#0e0e0e; --surface:#161616; --fill:#1e1e1c;
  --text:#f6f6f4; --secondary:#9b9b96; --border:#2a2a28;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.2);
  --ok:#5fbf7a; --warn:#e0b341; --bad:#f2726a;
  --high:#f2726a; --medium:#e0b341; --low:#9b9b96;
  --shadow:none;
}
html,body{background:var(--canvas);}
body{
  font-family:var(--font-sans); font-size:16px; line-height:24px; letter-spacing:-.16px;
  color:var(--text); -webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility;
  transition:background-color .2s ease,color .2s ease;
}
.wrap{max-width:1200px; margin:0 auto; padding:0 20px 96px;}
/* top bar: one hairline, generous air */
.topbar{display:flex; align-items:center; gap:12px; padding:28px 0 24px; border-bottom:1px solid var(--border); margin-bottom:48px;}
.brand{gap:12px;}
.logo{width:36px; height:36px; border-radius:12px; background:var(--accent); color:var(--accent-ink);
  font-size:16px; font-weight:600; letter-spacing:-.03em; box-shadow:none;}
.brand-name{font-size:16px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
.brand-sub{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px;}
/* controls: pill, quiet hover, visible focus */
.toggle,.btn,button.toggle{
  border:1px solid var(--border); background:var(--surface); color:var(--text);
  border-radius:var(--radius-pill); padding:8px 16px; font-size:14px; line-height:20px;
  font-weight:500; letter-spacing:-.14px; font-family:inherit; cursor:pointer;
  transition:background-color .18s ease,border-color .18s ease,color .18s ease;
}
.toggle:hover,.btn:hover{background:var(--fill); border-color:var(--border);}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px; border-radius:12px;}
/* display and section type: weight 500, tracking tightens with size */
h1{font-size:clamp(2rem,4.4vw,3.25rem); line-height:1.05; font-weight:500; letter-spacing:-.04em; margin:0 0 12px;}
.sub{color:var(--secondary); font-size:16px; line-height:24px; letter-spacing:-.16px; margin:0 0 32px; font-variant-numeric:tabular-nums;}
section{margin-bottom:48px;}
section>h2,section h2{font-size:1.5rem; line-height:1.15; font-weight:500; letter-spacing:-.03em;
  text-transform:none; color:var(--text); margin:0 0 20px;}
h3{font-size:17px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
a{color:inherit; text-decoration:underline; text-underline-offset:3px; text-decoration-thickness:1px;
  text-decoration-color:var(--border);}
a:hover{text-decoration-color:var(--text);}
/* stat cards: flat white on off-white, no border, no shadow */
.grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin-bottom:48px;}
@media (max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
.card,.panel,.group,.issue,.day,.stat{
  background:var(--surface); border:none; border-radius:var(--radius-card); box-shadow:none;
}
.card{padding:24px 24px 22px;}
.card .k{font-size:11px; line-height:16px; font-weight:600; text-transform:uppercase; letter-spacing:.09em; color:var(--secondary);}
.card .v{font-size:2rem; line-height:1.1; font-weight:500; letter-spacing:-.03em; margin:12px 0 4px; font-variant-numeric:tabular-nums;}
.card .n{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px; overflow-wrap:anywhere;}
/* panels */
.panel{overflow:hidden; margin-bottom:16px;}
.panel h3{margin:0; padding:20px 24px; background:transparent; border-bottom:1px solid var(--border);
  display:flex; gap:12px; align-items:center; flex-wrap:wrap;}
.panel h3 .muted{color:var(--secondary); font-weight:400; font-size:13px; line-height:20px; letter-spacing:-.13px;}
/* tables: hairline rows, tabular figures, no vertical rules */
table{width:100%; border-collapse:collapse; font-size:14px; line-height:22px;}
th,td{text-align:left; padding:12px 24px; border-bottom:1px solid var(--border); white-space:nowrap;
  font-variant-numeric:tabular-nums;}
th{background:transparent; color:var(--secondary); font-size:11px; line-height:16px; font-weight:600;
  text-transform:uppercase; letter-spacing:.09em; border-bottom:1px solid var(--border);}
tbody tr{transition:background-color .15s ease;}
tbody tr:hover td{background:var(--fill);}
tbody tr:last-child td{border-bottom:none;}
.mono,code,pre{font-family:var(--font-mono);}
td.mono{font-size:13px; letter-spacing:-.1px;}
.note{padding:12px 24px; color:var(--secondary); font-size:13px; line-height:20px; letter-spacing:-.13px;
  border-top:1px solid var(--border);}
.panel>.note:first-child{border-top:none;}
.sample{border-top:1px solid var(--border);}
/* pills */
.tag,.badge,.chip{display:inline-flex; align-items:center; height:22px; padding:0 10px;
  border-radius:var(--radius-pill); border:none; background:var(--fill); color:var(--text);
  font-size:11px; line-height:16px; font-weight:500; letter-spacing:.02em; text-transform:none;}
.tag.pk{background:var(--accent); color:var(--accent-ink); font-weight:600; letter-spacing:.04em;}
.badge.high{background:rgba(192,43,29,.12); color:var(--high);}
.badge.medium{background:rgba(154,103,0,.12); color:var(--medium);}
.badge.low{background:var(--fill); color:var(--secondary);}
.chip{background:var(--fill); color:var(--text);}
.null{color:var(--secondary); font-style:normal;}
.scroll{overflow-x:auto;}
.track,.bar,.meter{border-radius:var(--radius-pill); background:var(--fill); overflow:hidden;}
.track>i,.bar>i,.meter>i{border-radius:var(--radius-pill);}
footer{border-top:1px solid var(--border); color:var(--secondary); font-size:13px; line-height:20px;
  letter-spacing:-.13px; padding-top:24px; margin-top:8px;}
.empty,.empty-state{color:var(--secondary); padding:24px;}
@media (max-width:640px){
  .wrap{padding:0 16px 64px;}
  .topbar{padding:20px 0 16px; margin-bottom:32px;}
  .grid{grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; margin-bottom:32px;}
  .card{padding:20px; border-radius:20px;}
  .card .v{font-size:1.65rem; margin:8px 0 2px;}
  .panel{border-radius:20px;}
  .panel h3{padding:16px;}
  th,td{padding:10px 16px;}
  .note{padding:10px 16px;}
  section{margin-bottom:32px;}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important; animation:none !important;}}
"""

_JS = """
(function(){var KEY='codifyre-zipindex-theme';var btn=document.getElementById('theme-toggle');
try{if(window.localStorage.getItem(KEY)==='dark'){document.body.classList.add('dark');}}catch(e){}
function label(){btn.textContent=document.body.classList.contains('dark')?'Light mode':'Dark mode';}
label();
btn.addEventListener('click',function(){var dark=document.body.classList.toggle('dark');
try{window.localStorage.setItem(KEY,dark?'dark':'light');}catch(e){}label();});})();
"""


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _base(member) -> str:
    import os

    return os.path.basename(member.archive)


def render_text(
    index: Index,
    find: Sequence[str] = (),
    show_duplicates: bool = False,
    top: int = 5,
    limit: int = 0,
) -> str:
    kinds = ", ".join(f"{kind} {count}" for kind, count in sorted(index.kinds().items()))
    lines = [f"zipindex {__version__}"]
    lines.append(f"root: {index.root}")
    lines.append(
        f"archives: {len(index.archives)}" + (f" ({kinds})" if kinds else "")
        + f", files {len(index.members)}, total {human_bytes(index.total_size)}"
    )
    if index.broken:
        lines.append("")
        lines.append(f"unreadable ({len(index.broken)})")
        for archive in index.broken:
            lines.append(f"  {archive.path}  {archive.error}")

    rows = index.by_extension()
    if rows:
        lines.append("")
        lines.append("by type")
        shown = rows if limit <= 0 else rows[:limit]
        for suffix, count, size in shown:
            lines.append(f"  {suffix:<10} {count:>4} files  {human_bytes(size):>9}")
        if limit > 0 and len(rows) > limit:
            lines.append(f"  ... {len(rows) - limit} more")

    if show_duplicates:
        groups = index.duplicates()
        lines.append("")
        lines.append(f"duplicates ({len(groups)})")
        if not groups:
            lines.append("  none")
        for group in groups:
            lines.append(f"  {group.name} ({human_bytes(group.size)}) in {', '.join(_base_name(name) for name in group.archives)}")

    biggest = index.biggest(top)
    if biggest and top > 0:
        lines.append("")
        lines.append(f"largest ({len(biggest)})")
        for member in biggest:
            lines.append(f"  {human_bytes(member.size):>9}  {_base(member)}  {member.name}")

    unsafe = index.unsafe()
    if unsafe:
        lines.append("")
        lines.append(f"unsafe names ({len(unsafe)})")
        for member in unsafe:
            lines.append(f"  {_base(member)}  {member.name}")

    if find:
        matches = index.find(find)
        lines.append("")
        lines.append(f"find {', '.join(find)} ({len(matches)})")
        if not matches:
            lines.append("  no match")
        for member in matches:
            lines.append(f"  {_base(member)}  {member.name}  {human_bytes(member.size)}")
    return "\n".join(lines)


def _base_name(path: str) -> str:
    import os

    return os.path.basename(path)


def render_json(index: Index, find: Sequence[str] = (), show_duplicates: bool = False, top: int = 5) -> str:
    payload = {"tool": "zipindex", "version": __version__}
    payload.update(index.to_dict(find=find, duplicates=show_duplicates, top=top))
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_markdown(index: Index, find: Sequence[str] = (), show_duplicates: bool = False, top: int = 5) -> str:
    lines = [f"# zipindex {__version__}", ""]
    lines.append(
        f"`{index.root}`: {len(index.archives)} archives, {len(index.members)} files, "
        f"{human_bytes(index.total_size)} uncompressed."
    )
    rows = index.by_extension()
    if rows:
        lines.append("")
        lines.append("| type | files | size |")
        lines.append("| --- | ---: | ---: |")
        for suffix, count, size in rows:
            lines.append(f"| {suffix} | {count} | {human_bytes(size)} |")
    if show_duplicates:
        groups = index.duplicates()
        lines.append("")
        lines.append(f"## Duplicates ({len(groups)})")
        lines.append("")
        if groups:
            lines.append("| name | size | archives |")
            lines.append("| --- | ---: | --- |")
            for group in groups:
                lines.append(
                    f"| {group.name} | {human_bytes(group.size)} | "
                    + ", ".join(_base_name(name) for name in group.archives)
                    + " |"
                )
        else:
            lines.append("None.")
    biggest = index.biggest(top)
    if biggest and top > 0:
        lines.append("")
        lines.append(f"## Largest ({len(biggest)})")
        lines.append("")
        lines.append("| size | archive | member |")
        lines.append("| ---: | --- | --- |")
        for member in biggest:
            lines.append(f"| {human_bytes(member.size)} | {_base_name(member.archive)} | {member.name} |")
    if find:
        matches = index.find(find)
        lines.append("")
        lines.append(f"## Find {', '.join(find)} ({len(matches)})")
        lines.append("")
        if matches:
            lines.append("| archive | member | size |")
            lines.append("| --- | --- | ---: |")
            for member in matches:
                lines.append(f"| {_base_name(member.archive)} | {member.name} | {human_bytes(member.size)} |")
        else:
            lines.append("No match.")
    return "\n".join(lines)


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]], empty: str) -> str:
    if not rows:
        return f'<div class="note">{_esc(empty)}</div>'
    head = "".join(f"<th>{_esc(name)}</th>" for name in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{_esc(value)}</td>" for value in row) + "</tr>" for row in rows
    )
    return (
        '<div class="scroll sample"><table><thead><tr>' + head
        + "</tr></thead><tbody>" + body + "</tbody></table></div>"
    )


def build_html(
    index: Index,
    find: Sequence[str] = (),
    show_duplicates: bool = False,
    top: int = 5,
    generated_at: Optional[dt.datetime] = None,
) -> str:
    """Self-contained HTML dashboard: light by default, dark with a toggle."""

    stamp = generated_at or dt.datetime.now()
    groups = index.duplicates()
    cards = [
        ("Archives", str(len(index.archives)), f"{len(index.readable)} readable, {len(index.broken)} unreadable"),
        ("Files", str(len(index.members)), "inside those archives"),
        ("Uncompressed", human_bytes(index.total_size), "sum of the member sizes"),
        ("Duplicates", str(len(groups)), "same name and size in 2+ archives"),
    ]
    card_html = "".join(
        '<div class="card"><div class="k">' + _esc(k) + '</div><div class="v">' + _esc(v)
        + '</div><div class="n">' + _esc(n) + "</div></div>"
        for k, v, n in cards
    )

    extension_rows = [
        [suffix, str(count), human_bytes(size)] for suffix, count, size in index.by_extension()
    ]
    extension_panel = (
        '<div class="panel"><h3>By type<span class="tag">'
        + _esc(str(len(extension_rows)))
        + "</span></h3>"
        + _table(["type", "files", "size"], extension_rows, "No files inside any archive.")
        + "</div>"
    )

    duplicate_rows = [
        [group.name, human_bytes(group.size), ", ".join(_base_name(name) for name in group.archives)]
        for group in groups
    ]
    duplicate_panel = (
        '<div class="panel"><h3>Duplicates<span class="tag">'
        + _esc(str(len(duplicate_rows)))
        + "</span></h3>"
        + _table(["name", "size", "archives"], duplicate_rows, "No file appears in more than one archive.")
        + "</div>"
    )

    biggest_rows = [
        [human_bytes(member.size), _base_name(member.archive), member.name] for member in index.biggest(top)
    ]
    biggest_panel = (
        '<div class="panel"><h3>Largest<span class="tag">'
        + _esc(str(len(biggest_rows)))
        + "</span></h3>"
        + _table(["size", "archive", "member"], biggest_rows, "No files to rank.")
        + "</div>"
    )

    find_panel = ""
    if find:
        matches = index.find(find)
        rows = [[_base_name(member.archive), member.name, human_bytes(member.size)] for member in matches]
        find_panel = (
            '<section><h2>Find ' + _esc(", ".join(find)) + '</h2>'
            '<div class="panel"><h3>Matches<span class="tag">' + _esc(str(len(rows))) + "</span></h3>"
            + _table(["archive", "member", "size"], rows, "No member matches those patterns.")
            + "</div></section>"
        )

    broken_panel = ""
    if index.broken:
        items = "".join(
            '<div class="note">' + _esc(archive.path) + " &middot; " + _esc(archive.error) + "</div>"
            for archive in index.broken
        )
        broken_panel = '<section><h2>Unreadable</h2><div class="panel">' + items + "</div></section>"

    unsafe_panel = ""
    unsafe = index.unsafe()
    if unsafe:
        items = "".join(
            '<div class="note">' + _esc(_base_name(member.archive)) + " &middot; " + _esc(member.name) + "</div>"
            for member in unsafe[:20]
        )
        unsafe_panel = (
            '<section><h2>Unsafe names</h2><div class="panel">' + items + "</div></section>"
        )

    head = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        "<title>zipindex - archive index</title>\n"
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400..800&display=swap" rel="stylesheet">\n'
        "<style>" + _CSS + "</style>\n</head>\n<body>\n"
    )
    body = (
        '<div class="wrap">'
        '<div class="topbar"><div class="brand"><div class="logo">C</div>'
        '<div><div class="brand-name">Codifyre AI</div>'
        '<div class="brand-sub">zipindex ' + _esc(__version__) + "</div></div></div>"
        '<div class="spacer"></div>'
        '<button class="toggle" id="theme-toggle" type="button">Dark mode</button></div>'
        "<h1>Archive index</h1>"
        '<p class="sub">' + _esc(index.root) + " &middot; generated "
        + _esc(stamp.strftime("%Y-%m-%d %H:%M")) + "</p>"
        '<div class="grid">' + card_html + "</div>"
        "<section><h2>Contents</h2>" + extension_panel + duplicate_panel + biggest_panel + "</section>"
        + find_panel + broken_panel + unsafe_panel
        + "<footer>Built by Codifyre AI &middot; zipindex " + _esc(__version__)
        + " &middot; MIT licensed &middot; read-only: nothing is extracted or modified.</footer>"
        "</div>"
    )
    return head + body + "\n<script>" + _JS + "</script>\n</body>\n</html>\n"
