"""AI Morning landing page (docs/index.html): latest episode player, follow-by-feed-link steps for any phone or
browser, and the episode list. Rendered on every run from the same episodes as the feed. No network, no imports
from generate.py (it imports this module), so every value arrives as an argument.
"""
from datetime import date
from html import escape
from pathlib import Path


def _e(s):
    return escape(s or "", quote=True)


def _day(day):
    d = date.fromisoformat(day)
    return f"{d:%A}, {d:%B} {d.day}, {d.year}"


def _mins(seconds):
    return f"{seconds // 60} min"


CSS = """
:root{--bg:#faf8f5;--fg:#1d1d1f;--muted:#5c5c66;--card:#fff;--line:#e4e0da;--accent:#b4461e;--accent-fg:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececef;--muted:#a3a3ad;--card:#1d1d21;--line:#2e2e34;
--accent:#f08a5d;--accent-fg:#141416}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:720px;margin:0 auto;padding:28px 16px 56px}
a{color:var(--accent)}
header{display:flex;gap:18px;align-items:center}
header img{width:112px;height:112px;border-radius:14px;flex:none}
h1{margin:0;font-size:1.9rem;letter-spacing:-.01em}
h2{font-size:1.15rem;margin:34px 0 10px}
.muted{color:var(--muted);font-size:.93rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:14px 0}
.latest h3{margin:2px 0 2px;font-size:1.2rem}
audio{width:100%;margin:10px 0 4px}
.feed{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0 4px}
.feed code{flex:1 1 260px;min-width:0;overflow-wrap:anywhere;background:var(--bg);border:1px solid var(--line);
border-radius:8px;padding:8px 10px;font-size:.88rem}
button,.btn{background:var(--accent);color:var(--accent-fg);border:0;border-radius:999px;padding:9px 16px;
font:600 .93rem system-ui,sans-serif;cursor:pointer;text-decoration:none;display:inline-block}
.apps{display:grid;gap:10px;margin-top:12px}
.apps div{border-top:1px solid var(--line);padding-top:10px}
.apps b{display:block}
details{border-top:1px solid var(--line);padding:12px 0}
summary{cursor:pointer;font-weight:600}
summary span{font-weight:400}
footer{margin-top:36px;border-top:1px solid var(--line);padding-top:16px}
@media (max-width:480px){header{flex-direction:column;align-items:flex-start}h1{font-size:1.6rem}}
"""

COPY_JS = """
document.getElementById('copy').addEventListener('click',function(){
  var b=this,u=document.getElementById('feedurl').textContent;
  (navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).then(function(){b.textContent='Copied'},
  function(){b.textContent='Select and copy the link'});
  setTimeout(function(){b.textContent='Copy feed link'},2500);
});
"""


def render_index(episodes, base_url, show):
    """episodes: newest first (the feed's public episodes). show: title, description, disclosure, email,
    apple_url, spotify_url. Episode notes_html is our own show-notes HTML, already escaped."""
    feed = f"{base_url}/feed.xml"
    t = _e(show["title"])
    listed = "".join(
        f'<a class="btn" href="{_e(show[k])}">{label}</a> '
        for k, label in (("apple_url", "Apple Podcasts"), ("spotify_url", "Spotify")) if show.get(k))
    if episodes:
        ep = episodes[0]
        latest = (f'<div class="card latest"><div class="muted">Latest · {_day(ep["date"])} · {_mins(ep["seconds"])}</div>'
                  f'<h3>{_e(ep["title"])}</h3>'
                  f'<audio controls preload="none" src="{_e(base_url + "/" + ep["file"])}"></audio></div>')
    else:
        latest = '<div class="card"><p>First episode coming soon.</p></div>'
    items = "".join(
        f'<details><summary>{_e(e["title"])} <span class="muted">· {_day(e["date"])}</span></summary>'
        f'<audio controls preload="none" src="{_e(base_url + "/" + e["file"])}"></audio>{e["notes_html"]}</details>'
        for e in episodes)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title><meta name="description" content="{_e(show["description"])}">
<link rel="alternate" type="application/rss+xml" title="{t}" href="{_e(feed)}">
<meta property="og:title" content="{t}"><meta property="og:image" content="{_e(base_url)}/cover.png">
<style>{CSS}</style></head>
<body><main>
<header><img src="cover.png" alt="{t} cover"><div><h1>{t}</h1>
<p class="muted">A daily ten-minute AI briefing by two hosts: models and labs, AI engineering and agents, AI security.</p></div></header>
<p class="muted">{_e(show["disclosure"])}</p>
{latest}
<h2>Follow on any phone</h2>
<div class="card">
{f'<p>{listed}</p>' if listed else ''}
<p>Every podcast app can follow a show by its feed link. Copy it, then add it in your app:</p>
<div class="feed"><code id="feedurl">{_e(feed)}</code><button id="copy" type="button">Copy feed link</button></div>
<div class="apps">
<div><b>Pocket Casts</b> (Android, iPhone, web) <a href="https://pocketcasts.com/follow/{_e(feed)}">Open in Pocket Casts</a>, or paste the link into its search.</div>
<div><b>AntennaPod</b> (Android, free) Menu → Add podcast → Add podcast by RSS address → paste.</div>
<div><b>Podcast Addict</b> (Android) The + button → RSS feed → paste.</div>
<div><b>YouTube Music</b> (Android, iPhone) Library → Podcasts → Add podcast → Add a podcast by RSS feed → paste.</div>
<div><b>No app?</b> Just listen on this page; it updates every morning.</div>
</div></div>
<h2>Episodes</h2>
{items or '<p class="muted">No episodes yet.</p>'}
<footer class="muted"><p>Episodes stay online for 30 days.</p>
<p>Spotted a mistake? Corrections: <a href="mailto:{_e(show["email"])}">{_e(show["email"])}</a></p></footer>
</main><script>{COPY_JS}</script></body></html>
"""


def write_index(path, html):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(html, encoding="utf-8")
