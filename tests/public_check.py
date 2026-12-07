"""Public-show checks (2026-12-04 launch plan). Imported by selfcheck.py; no network, no API."""
import generate as g

# Task 1: no personal details in the prompt; the AI disclosure is asked for and enforced
P = g.SYSTEM_PROMPT
for banned in ("Chicago", "weather", "Weather", "one listener", "your build"):
    assert banned not in P, banned
assert "written by AI" in P
assert not hasattr(g, "fetch_weather") and not hasattr(g, "PLACE")
assert "weather" not in g.SHOW_DESCRIPTION.lower()
assert g.TEXT_DISCLOSURE in g.SHOW_DESCRIPTION and g.CONTACT_EMAIL == "aimorning.podcast@proton.me"
assert "reviewed" not in (g.TEXT_DISCLOSURE + g.SPOKEN_DISCLOSURE).lower()
t = [("ANDREW", "Good morning!"), ("AVA", "Morning."), ("ANDREW", "First story.")]
out = g.ensure_disclosure(t)
assert out[1] == ("AVA", g.SPOKEN_DISCLOSURE) and len(out) == 4, out
ok = [("ANDREW", "Hi."), ("AVA", "AI Morning is written by AI and read by synthetic voices.")]
assert g.ensure_disclosure(ok) == ok
# 2026-12-05: a disclosure the model wrote too late is moved up, never spoken twice
late = t + [("AVA", "Second cup."), ("ANDREW", g.SPOKEN_DISCLOSURE), ("AVA", g.SPOKEN_DISCLOSURE + " Now, money.")]
out = g.ensure_disclosure(late)
assert out[1] == ("AVA", g.SPOKEN_DISCLOSURE), out
assert sum(s.count(g.SPOKEN_DISCLOSURE) for _, s in out) == 1, out
assert out[-1] == ("AVA", "Now, money.") and len(out) == 6, out
# said on time and then repeated: only the first stays
out = g.ensure_disclosure([("ANDREW", "Hi."), ("AVA", g.SPOKEN_DISCLOSURE), ("ANDREW", g.SPOKEN_DISCLOSURE)])
assert out == [("ANDREW", "Hi."), ("AVA", g.SPOKEN_DISCLOSURE)], out
# news about code "written by AI" is not the show's disclosure
out = g.ensure_disclosure([("ANDREW", "Hi."), ("AVA", "More code is written by AI.")])
assert out[1] == ("AVA", g.SPOKEN_DISCLOSURE) and len(out) == 3, out
prompt = g.build_prompt(g.datetime(2026, 12, 5, tzinfo=g.TZ), {}, {"engineering": [], "security": []},
                        {"opening": "o", "tone": "t", "dynamic": "d", "signoff": "s"}, {"episodes": []})
assert "WEATHER" not in prompt and "Central" not in prompt
assert not any("weather" in o.lower() for o in g.OPENINGS)

# Task 2: Google Chirp only; up to 2 failed turns are dropped, more fails the run
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402


def _fake(fail):
    def one(who, said, path):
        if said in fail:
            raise RuntimeError("boom")
        Path(path).write_bytes(b"x" * 2000)
    return one


_turns = [("ANDREW", str(i)) for i in range(10)]
with tempfile.TemporaryDirectory() as _d:
    _paths, _dropped = g.voice_all(_turns, Path(_d), one=_fake({"3", "7"}))
    assert len(_paths) == 8 and _dropped == 2, (_paths, _dropped)
    try:
        g.voice_all(_turns, Path(_d), one=_fake({"1", "2", "3"}))
        raise AssertionError("three failed turns must fail the run")
    except RuntimeError as exc:
        assert "voices failed" in str(exc)
_src = open(g.__file__, encoding="utf-8").read()
assert "edge_tts" not in _src and "gtts" not in _src.lower()
_req = (Path(g.__file__).parent / "requirements.txt").read_text(encoding="utf-8")
assert "edge-tts" not in _req and "gTTS" not in _req

# Task 3: feed owner email, disclosure, stylesheet, 30 episodes, public cut-over date
assert g.KEEP_EPISODES == 30
_saved = (g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.NEW_FEED_URL, g.BASE_URL)
with tempfile.TemporaryDirectory() as _d:
    g.DOCS = Path(_d); g.EPISODES = g.DOCS / "episodes"; g.EPISODES.mkdir()
    g.BASE_URL = "https://x.test/ai-morning"; g.PUBLIC_FROM = "2026-12-05"; g.NEW_FEED_URL = ""
    _h = {"episodes": []}
    for _day in ("2026-12-03", "2026-12-05", "2026-12-06"):
        (g.EPISODES / f"{_day}.mp3").write_bytes(b"x")
        _h["episodes"].append({"date": _day, "title": f"T {_day}", "summary": "S", "notes_html": "<p>n</p>",
                               "file": f"episodes/{_day}.mp3", "bytes": 1, "seconds": 600,
                               "published": f"{_day}T07:00:00-06:00"})
    assert [e["date"] for e in g.public_episodes(_h)] == ["2026-12-06", "2026-12-05"]
    g.prune(_h)
    assert not (g.EPISODES / "2026-12-03.mp3").exists()
    assert (g.EPISODES / "2026-12-05.mp3").exists() and (g.EPISODES / "2026-12-06.mp3").exists()
    assert len(_h["episodes"]) == 3  # history entry kept for opening/ending de-duplication
    g.build_feed(_h)
    _feed = (g.DOCS / "feed.xml").read_text(encoding="utf-8")
    assert _feed.startswith("<?xml version='1.0' encoding='utf-8'?>\n<?xml-stylesheet type=\"text/xsl\" href=\"feed.xsl\"?>"), _feed[:120]
    assert "<itunes:email>aimorning.podcast@proton.me</itunes:email>" in _feed
    assert _feed.index("<itunes:owner>") < _feed.index("<itunes:email>") < _feed.index("</itunes:owner>")
    assert "itunes:block" not in _feed and "2026-12-03" not in _feed  # listed in directories from 2026-12-07
    assert '<itunes:category text="Technology" />' in _feed, "Apple reads the category from the text attribute"
    from xml.etree import ElementTree as _ET  # noqa: E402
    _items = _ET.fromstring(_feed.split("\n", 2)[2]).find("channel").findall("item")
    _CT = "{http://purl.org/rss/1.0/modules/content/}encoded"
    assert len(_items) == 2
    assert all(i.find("description").text.endswith(g.TEXT_DISCLOSURE) for i in _items)
    assert all(g.TEXT_DISCLOSURE in i.find(_CT).text for i in _items)
    assert "new-feed-url" not in _feed
    g.NEW_FEED_URL = "https://x.test/ai-morning/feed.xml"
    g.build_feed(_h)
    assert "<itunes:new-feed-url>https://x.test/ai-morning/feed.xml</itunes:new-feed-url>" in (g.DOCS / "feed.xml").read_text(encoding="utf-8")
g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.NEW_FEED_URL, g.BASE_URL = _saved
assert (Path(g.__file__).parent / "docs" / "feed.xsl").exists() and (Path(g.__file__).parent / "docs" / ".nojekyll").exists()

# Task 4: landing page (landing.py)
import landing  # noqa: E402
_show = {"title": "AI Morning", "description": "Desc", "disclosure": g.TEXT_DISCLOSURE,
         "email": "aimorning.podcast@proton.me", "apple_url": "", "spotify_url": ""}
_ep = {"date": "2026-12-05", "title": '<b>A & "B"</b>', "notes_html": "<p>notes</p>", "file": "episodes/2026-12-05.mp3",
       "seconds": 600}
_html = landing.render_index([_ep], "https://x.test/ai-morning", _show)
assert '&lt;b&gt;A &amp; &quot;B&quot;&lt;/b&gt;' in _html and '<b>A & "B"</b>' not in _html
assert '<audio' in _html and 'src="https://x.test/ai-morning/episodes/2026-12-05.mp3"' in _html
assert "https://x.test/ai-morning/feed.xml" in _html and g.TEXT_DISCLOSURE in _html
for _app in ("pocketcasts.com", "AntennaPod", "Podcast Addict", "YouTube Music"):
    assert _app in _html, _app
assert "Apple Podcasts" not in _html and "Spotify" not in _html
assert "Apple Podcasts" in landing.render_index([_ep], "https://x.test/ai-morning", {**_show, "apple_url": "https://podcasts.apple.com/x"})
assert "Chicago" not in _html and "Episodes stay online for 30 days." in _html
assert "mailto:aimorning.podcast@proton.me" in _html
assert "First episode coming soon." in landing.render_index([], "https://x.test/ai-morning", _show)
assert "landing.write_index(" in open(g.__file__, encoding="utf-8").read()

# 2026-12-07: TLDR's own community plugs are ads, not stories
_page = ('<h3><a href="https://tldr.tech/community/intro">Join 5,000 builders in TLDR Community</a></h3>'
         '<h3><a href="https://a.test/story">A real story</a></h3>')
assert [i["url"] for i in g.parse_tldr(_page)] == ["https://a.test/story"], g.parse_tldr(_page)

# 2026-12-07: Spotify is live. The publish step passes no directory URLs, so the default must carry the link
assert g.SPOTIFY_URL == "https://open.spotify.com/show/6gDqCxXCIV4rIRqka7OtqV", g.SPOTIFY_URL
_saved = g.DOCS
with tempfile.TemporaryDirectory() as _d:
    g.DOCS = Path(_d)
    g.build_index({"episodes": []})
    assert g.SPOTIFY_URL in (g.DOCS / "index.html").read_text(encoding="utf-8")
    assert g.APPLE_URL == "https://podcasts.apple.com/us/podcast/ai-morning/id6844272357", g.APPLE_URL
    assert g.APPLE_URL in (g.DOCS / "index.html").read_text(encoding="utf-8")
g.DOCS = _saved

# Security review 2026-12-04: fail closed on a missing/bad PUBLIC_FROM; only http(s) links in show notes
_saved_pf = g.PUBLIC_FROM
_hh = {"episodes": [{"date": "2026-12-06"}]}
for _bad in ("", "soon", "2026-13-40x"):
    g.PUBLIC_FROM = _bad
    assert g.public_episodes(_hh) == [], _bad
g.PUBLIC_FROM = _saved_pf
_evil = {"engineering": [{"title": "x", "url": "javascript:alert(1)"}, {"title": "ok", "url": "https://a.test/p"}],
         "security": [{"title": "d", "url": "data:text/html,hi"}]}
_n = g.show_notes({}, _evil)
assert "javascript:" not in _n and "data:" not in _n and 'href="https://a.test/p"' in _n, _n

# Task 5: workflow mirrors docs/ into the public site repo; watchdog reads the public feed
_root = Path(g.__file__).parent
_wf = (_root / ".github" / "workflows" / "daily.yml").read_text(encoding="utf-8")
for _need in ("repository: AutomAIton/ai-morning", "ssh-key: ${{ secrets.SITE_DEPLOY_KEY }}",
              "PUBLIC_FROM: ${{ vars.PUBLIC_FROM }}",
              "NEW_FEED_URL: ${{ vars.NEW_FEED_URL }}", "APPLE_URL: ${{ vars.APPLE_URL }}",
              "SPOTIFY_URL: ${{ vars.SPOTIFY_URL }}"):
    assert _need in _wf, _need
assert "LISTENER_NAME" not in _wf
_mirror = _wf[_wf.index("- name: Mirror site"):]
assert "if: always()" in _mirror.split("- name:", 2)[1]
_cu = (_root / "tools" / "vps" / "ai-morning-catchup.sh").read_text(encoding="utf-8")
assert "automaiton.github.io/ai-morning/feed.xml" in _cu and "raw.githubusercontent.com" not in _cu

# Launch order: rebuild_site() cleans docs/ (feed, page, old audio) without making an episode
_saved = (g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.BASE_URL)
with tempfile.TemporaryDirectory() as _d:
    g.DOCS = Path(_d); g.EPISODES = g.DOCS / "episodes"; g.EPISODES.mkdir()
    g.BASE_URL = "https://x.test/ai-morning"; g.PUBLIC_FROM = "2026-12-05"
    (g.EPISODES / "2026-12-04.mp3").write_bytes(b"x")
    _h = {"episodes": [{"date": "2026-12-04", "title": "Old", "summary": "Chicago", "notes_html": "<p>Chicago</p>",
                        "file": "episodes/2026-12-04.mp3", "bytes": 1, "seconds": 600,
                        "published": "2026-12-04T07:00:00-06:00"}]}
    g.rebuild_site(_h)
    assert list(g.EPISODES.glob("*.mp3")) == []
    assert "Chicago" not in (g.DOCS / "feed.xml").read_text(encoding="utf-8")
    assert "First episode coming soon." in (g.DOCS / "index.html").read_text(encoding="utf-8")
g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.BASE_URL = _saved
assert "--rebuild-site" in open(g.__file__, encoding="utf-8").read()

# Mirror allowlist: stage_site() copies only the public files and the MP3s the public feed lists
_saved = (g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.BASE_URL)
with tempfile.TemporaryDirectory() as _d, tempfile.TemporaryDirectory() as _out:
    g.DOCS = Path(_d); g.EPISODES = g.DOCS / "episodes"; g.EPISODES.mkdir()
    g.BASE_URL = "https://x.test/ai-morning"; g.PUBLIC_FROM = "2026-12-05"
    for _name in ("feed.xsl", "cover.png", ".nojekyll", "secret-notes.txt"):
        (g.DOCS / _name).write_text("x", encoding="utf-8")
    for _day in ("2026-12-04", "2026-12-05"):
        (g.EPISODES / f"{_day}.mp3").write_bytes(b"x")
    _h = {"episodes": [{"date": "2026-12-05", "title": "New", "summary": "S", "notes_html": "<p>n</p>",
                        "file": "episodes/2026-12-05.mp3", "bytes": 1, "seconds": 600,
                        "published": "2026-12-05T07:00:00-06:00"}]}
    g.build_feed(_h); g.build_index(_h)
    _o = Path(_out); (_o / ".git").mkdir(); (_o / ".git" / "HEAD").write_text("x", encoding="utf-8")
    (_o / "stale.html").write_text("x", encoding="utf-8")
    g.stage_site(_o, history=_h)
    _got = sorted(str(p.relative_to(_o)).replace("\\", "/") for p in _o.rglob("*") if p.is_file())
    assert _got == [".git/HEAD", ".nojekyll", "cover.png", "episodes/2026-12-05.mp3", "feed.xml", "feed.xsl",
                    "index.html"], _got
    g.PUBLIC_FROM = ""
    try:
        g.stage_site(_o, history=_h); raise AssertionError("stage_site must refuse without PUBLIC_FROM")
    except SystemExit:
        pass
g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.BASE_URL = _saved
assert "python generate.py --stage-site site" in _wf_now if (_wf_now := (Path(g.__file__).parent / ".github/workflows/daily.yml").read_text(encoding="utf-8")) else False
assert "rsync" not in _wf_now

# Final review fixes
# C1: stage_site rebuilds feed + page from history itself, so a stale old-style docs/feed.xml never ships
_saved = (g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.BASE_URL)
with tempfile.TemporaryDirectory() as _d, tempfile.TemporaryDirectory() as _out:
    g.DOCS = Path(_d); g.EPISODES = g.DOCS / "episodes"; g.EPISODES.mkdir()
    g.BASE_URL = "https://x.test/ai-morning"; g.PUBLIC_FROM = "2026-12-05"
    (g.DOCS / "feed.xml").write_text("<rss><channel><description>Chicago weather</description><item><enclosure "
                                     'url="https://x.test/ai-morning/episodes/2026-12-04.mp3"/></item></channel></rss>',
                                     encoding="utf-8")
    (g.EPISODES / "2026-12-04.mp3").write_bytes(b"x")
    _old = {"episodes": [{"date": "2026-12-04", "title": "Old", "summary": "Chicago", "notes_html": "<p>Chicago</p>",
                          "file": "episodes/2026-12-04.mp3", "bytes": 1, "seconds": 600,
                          "published": "2026-12-04T07:00:00-06:00"}]}
    g.stage_site(Path(_out), history=_old)
    _staged = sorted(p.name for p in Path(_out).rglob("*") if p.is_file())
    assert "2026-12-04.mp3" not in _staged, _staged
    assert "Chicago" not in (Path(_out) / "feed.xml").read_text(encoding="utf-8")
    assert "Chicago" not in (Path(_out) / "index.html").read_text(encoding="utf-8")
g.DOCS, g.EPISODES, g.PUBLIC_FROM, g.BASE_URL = _saved
# I1: settings are checked before the paid Claude call
_saved = (g.PUBLIC_FROM, g.BASE_URL, g.GOOGLE_TTS_KEY)
g.PUBLIC_FROM, g.BASE_URL, g.GOOGLE_TTS_KEY = "2026-12-05", "https://x.test", "k"
assert g.preflight() is None
for _attr, _val in (("PUBLIC_FROM", ""), ("BASE_URL", ""), ("GOOGLE_TTS_KEY", "")):
    _keep = getattr(g, _attr); setattr(g, _attr, _val)
    assert g.preflight(), _attr
    setattr(g, _attr, _keep)
g.PUBLIC_FROM, g.BASE_URL, g.GOOGLE_TTS_KEY = _saved
_main = open(g.__file__, encoding="utf-8").read()
assert _main.index("preflight()", _main.index("def main(")) < _main.index("write_script(build_prompt", _main.index("def main("))
# I2: a failed disclosure turn is never dropped silently
with tempfile.TemporaryDirectory() as _d:
    _t = [("ANDREW", "Hi."), ("AVA", g.SPOKEN_DISCLOSURE), ("ANDREW", "News.")]
    try:
        g.voice_all(_t, Path(_d), one=_fake({g.SPOKEN_DISCLOSURE}))
        raise AssertionError("disclosure turn failure must fail the run")
    except RuntimeError as exc:
        assert "disclosure" in str(exc)
# I3: the mirror publishes what the private repo has on origin/main, not an unpushed local commit
_wf2 = (Path(g.__file__).parent / ".github/workflows/daily.yml").read_text(encoding="utf-8")
assert "git checkout origin/main -- docs data" in _wf2
# Openings from before the public show (they can name the city) are not fed back to the model
_saved_pf = g.PUBLIC_FROM; g.PUBLIC_FROM = "2026-12-05"
_hist = {"episodes": [{"date": "2026-12-04", "opening": "A little after seven in Chicago", "closing": "Bye Chicago"},
                      {"date": "2026-12-05", "opening": "Morning all", "closing": "Bye"}]}
_pr = g.build_prompt(g.datetime(2026, 12, 6, tzinfo=g.TZ), {}, {"engineering": [], "security": []},
                     {"opening": "o", "tone": "t", "dynamic": "d", "signoff": "s"}, _hist)
assert "Chicago" not in _pr and "Morning all" in _pr
g.PUBLIC_FROM = _saved_pf
