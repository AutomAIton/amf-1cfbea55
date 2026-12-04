# AI Morning public launch, Phase A: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The show gets a public site repo with a landing page. The episode is de-personalised and carries an AI disclosure, and only the Google Chirp voices are used. The feed stays `itunes:block Yes` until Gate A passes.

**Architecture:** `generate.py` keeps writing the site into `docs/` of this repo, which becomes private. A workflow step mirrors `docs/` into a new public repo `AutomAIton/ai-morning`, served by GitHub Pages. The mirror runs on every workflow run, so a failed mirror heals itself on the next hourly attempt. A new `site.py` renders `index.html`. `feed.xsl` is a static file in `docs/`.

**Tech Stack:** Python 3.12, stdlib `xml.etree`, GitHub Actions, GitHub Pages, deploy key over SSH.

**Spec:** the approved plan, kept outside this repo (`~/.claude/plans/model-claude-opus-5-5-effort-m-spicy-milner-of-9658a265-8ddd-42ae-90e4-78c4cc0d92c6.md`), Phase A.

## Global Constraints
- Contact: `CONTACT_EMAIL` defaults to `aimorning.podcast@proton.me` (operator-approved public address).
- Spoken disclosure, verbatim: `Quick note before we start: AI Morning is written by AI and read by synthetic voices.`
- Text disclosure, verbatim: `Written by Claude (AI) and voiced by Google synthetic voices. It may contain errors. Corrections: aimorning.podcast@proton.me`
- Never claim a human reviewed the episode.
- No weather, no city and no listener name anywhere in the prompt, script, notes, feed or page.
- `STACK_RULE`, `stack_news_rule`, `roster.py`, `drop_leaks` and `public_guard` keep their behaviour.
- Voices: Google Chirp 3 HD only (`en-US-Chirp3-HD-Charon`, `en-US-Chirp3-HD-Aoede`). Remove edge-tts and gTTS from code and `requirements.txt`.
- `KEEP_EPISODES` = 30. `itunes:block` stays `Yes` in Phase A.
- The public repo holds only `index.html`, `feed.xml`, `feed.xsl`, `cover.png`, `.nojekyll` and `episodes/*.mp3`.
- No private values (stack, context, roster, personal email) in either repo.

## Review Focus
1. **Old personalised episodes leak onto the public site.** Episodes dated before `PUBLIC_FROM` must not appear in the feed or the page, and their MP3 files must be deleted from `docs/episodes`. Test in Task 3.
2. **Chirp fails on a few turns.** Up to 2 failed turns are dropped and logged. More than 2 fails the run, and nothing is published. Test in Task 2.
3. **Claude omits the disclosure.** If no turn among the first 4 contains `written by AI`, the fixed disclosure turn is inserted after turn 0. Test in Task 1.
4. **The site mirror fails after the private repo has already committed the episode.** The next run must still mirror. The step runs `if: always()` and does not depend on a new episode. Checked in Task 5.
5. **Episode titles or notes contain `<`, `&` or quotes.** All page text goes through `esc`. Test in Task 4.

---

### Task 1: De-personalise the script and add the spoken disclosure

**Files:**
- Modify: `generate.py`: config (`PLACE`, `LAT`, `LON`, `LISTENER`), the weather block (lines 131-166), `OPENINGS[0]`, `greet`, `CONTEXT_RULE`, `SYSTEM_PROMPT`, `build_prompt`, `main()` weather loop, `SHOW_DESCRIPTION`, docstring
- Test: `tests/public_check.py` (new, imported by `tests/selfcheck.py`), plus edits to `tests/selfcheck.py`

**Interfaces:**
- Produces:
  - `SPOKEN_DISCLOSURE: str`
  - `ensure_disclosure(turns: list[tuple[str, str]]) -> list[tuple[str, str]]`
  - `build_prompt(now, tldr, blogs, picks, history, drop_security=False, stack_names=())` (the `weather` parameter is removed)

- [ ] **Step 1: Write failing tests in `tests/public_check.py`**
```python
import generate as g
P = g.SYSTEM_PROMPT
for banned in ("Chicago", "weather", "Weather", "one listener", "your build"):
    assert banned not in P, banned
assert "written by AI" in P  # the prompt asks for the disclosure line
assert not hasattr(g, "fetch_weather") and not hasattr(g, "PLACE")
assert "weather" not in g.SHOW_DESCRIPTION.lower()
t = [("ANDREW", "Good morning!"), ("AVA", "Morning."), ("ANDREW", "First story.")]
out = g.ensure_disclosure(t)
assert out[1] == ("AVA", g.SPOKEN_DISCLOSURE) and len(out) == 4
ok = [("ANDREW", "Hi."), ("AVA", "AI Morning is written by AI and read by synthetic voices.")]
assert g.ensure_disclosure(ok) == ok
prompt = g.build_prompt(g.datetime(2026, 12, 5, tzinfo=g.TZ), {}, {"engineering": [], "security": []},
                        {"opening": "o", "tone": "t", "dynamic": "d", "signoff": "s"}, {"episodes": []})
assert "WEATHER" not in prompt and "Central" not in prompt
```
Then in `tests/selfcheck.py`, delete the weather, `show_notes(weather…)` and `_window` assertions and the `VOICE_A` assertion, and add `import public_check` before `print("OK")`.

- [ ] **Step 2: Run** `python tests/selfcheck.py`. Expected: FAIL on the first `banned` assertion.

- [ ] **Step 3: Implement**
  - Delete `PLACE`, `LAT`, `LON`, `LISTENER`, `WMO`, `_window`, `WEATHER_ROUNDS`, `fetch_weather` and the `main()` weather loop.
  - Set `SHOW_DESCRIPTION` to `"A daily briefing on AI for people who build and secure it: models and labs, AI engineering and agents, and AI security. Two hosts, ten to twelve minutes. " + TEXT_DISCLOSURE`. Define `TEXT_DISCLOSURE` (the verbatim global) and `CONTACT_EMAIL = env("CONTACT_EMAIL", "aimorning.podcast@proton.me")` here; the disclosure is built with `CONTACT_EMAIL`.
  - `SYSTEM_PROMPT` opening: `You write the script for "AI Morning", a public daily podcast for listeners who build AI agent systems and work in AI security, so they care about …`.
  - Segments become: (1) greeting, then one host says the disclosure line `{SPOKEN_DISCLOSURE}`, (2) AI news, (3) AI security, (4) Try this, (5) sign-off. Delete the weather rule. Keep the metric rule, without the temperature clause's link to weather.
  - `greet` becomes the fixed `"Greet the listeners warmly."`
  - `CONTEXT_RULE` keeps the private context but replaces the allusion sentence with: `Listeners are the public, so never address or mention anyone's own project ("your build", "your agent system"); use this only to judge which Try this items are most useful.`
  - `OPENINGS[0]`: `"… between the hosts before the news."`
  - `build_prompt`: drop the `weather` parameter and the WEATHER block. The first line becomes `f"Today is {now:%A, %B %d, %Y}. Listeners hear this in the morning."`
  - `ensure_disclosure`: if no turn in `turns[:4]` contains `"written by AI"` (case-insensitive), insert `(HOST_B.upper(), SPOKEN_DISCLOSURE)` at index 1. Call it in `main()` right after `drop_leaks`.
  - Update both `build_prompt(...)` calls in `main()`.

- [ ] **Step 4: Run** `python tests/selfcheck.py`. Expected: `OK`.

- [ ] **Step 5: Commit** `git add generate.py tests/selfcheck.py tests/public_check.py && git commit -m "De-personalise the episode and add the AI disclosure"`

### Task 2: Chirp-only voices

**Files:**
- Modify: `generate.py` (lines 518-643, voice config lines 66-78), `requirements.txt`
- Test: `tests/public_check.py`

**Interfaces:**
- Produces: `voice_all(turns, folder, one=_google_one) -> tuple[list[Path], int]` (paths, dropped-turn count); `synthesize(turns, out_path) -> tuple[str, int]` (unchanged signature, engine is always `"google-chirp"`)

- [ ] **Step 1: Write failing tests**
```python
import tempfile
from pathlib import Path
def fake(fail_idx):
    def one(who, said, path):
        if said in fail_idx: raise RuntimeError("boom")
        Path(path).write_bytes(b"x" * 2000)
    return one
turns = [("ANDREW", str(i)) for i in range(10)]
with tempfile.TemporaryDirectory() as d:
    paths, dropped = g.voice_all(turns, Path(d), one=fake({"3", "7"}))
    assert len(paths) == 8 and dropped == 2
    try:
        g.voice_all(turns, Path(d), one=fake({"1", "2", "3"})); raise AssertionError("should fail")
    except RuntimeError: pass
src = open(g.__file__, encoding="utf-8").read()
assert "edge_tts" not in src and "gtts" not in src.lower()
req = open(Path(g.__file__).parent / "requirements.txt").read()
assert "edge-tts" not in req and "gTTS" not in req
```
- [ ] **Step 2: Run** `python tests/selfcheck.py`. Expected: FAIL (`voice_all` is missing).
- [ ] **Step 3: Implement**
  - Delete `VOICE_A`, `VOICE_B`, `EDGE_CHAIN`, `RATE`, `_gtts_one`, `_edge_one` and `_edge_all`.
  - `voice_all` calls `one(who, said, p)` for each turn. On an exception it logs `turn i (Who): ExcType` and skips the turn. It raises `RuntimeError("voices failed on N turns")` once more than 2 turns have failed.
  - `synthesize` exits with `"GOOGLE_TTS_API_KEY is not set."` if the key is empty, then calls `voice_all` and returns `("google-chirp", seconds)`.
  - Remove `edge-tts` and `gTTS` from `requirements.txt`, and remove `asyncio` if it is no longer used.
- [ ] **Step 4: Run** `python tests/selfcheck.py`. Expected: `OK`.
- [ ] **Step 5: Commit** `git add generate.py requirements.txt tests/public_check.py && git commit -m "Voice with Google Chirp only; drop unlicensed fallbacks"`

### Task 3: Feed: owner, disclosure, stylesheet, retention, public cut-over

**Files:**
- Modify: `generate.py` (`KEEP_EPISODES`, `show_notes`, `build_feed`, `prune`, `main()` history append)
- Create: `docs/feed.xsl`, `docs/.nojekyll`
- Test: `tests/public_check.py`, and `tests/roster_check.py:172` (becomes `"show_notes(tldr, blogs, stack.guard)"`)

**Interfaces:**
- Produces:
  - `PUBLIC_FROM = env("PUBLIC_FROM", "")`
  - `NEW_FEED_URL = env("NEW_FEED_URL", "")`
  - `public_episodes(history) -> list[dict]`: newest first, `date >= PUBLIC_FROM`, at most `KEEP_EPISODES`
  - `build_feed(history)`: writes `docs/feed.xml`
  - `show_notes(tldr, blogs, guard=R.NO_GUARD) -> str`

- [ ] **Step 1: Write failing tests.** Build a history of 3 episodes, dated `2026-12-03`, `2026-12-05` and `2026-12-06`. Set `g.PUBLIC_FROM = "2026-12-05"` and point `g.DOCS` and `g.EPISODES` at a temp directory holding all 3 MP3s. Then assert:
  - `[e["date"] for e in g.public_episodes(h)] == ["2026-12-06", "2026-12-05"]`.
  - After `g.prune(h)`, `episodes/2026-12-03.mp3` no longer exists, the other two do, and `len(h["episodes"]) == 3` (the history entry stays so opening and ending de-duplication still works).
  - After `g.build_feed(h)`, the feed text:
    - starts with `<?xml version='1.0' encoding='utf-8'?>\n<?xml-stylesheet type="text/xsl" href="feed.xsl"?>`;
    - contains `<itunes:email>aimorning.podcast@proton.me</itunes:email>` inside `<itunes:owner>`;
    - contains `<itunes:block>Yes</itunes:block>`;
    - contains no `2026-12-03`;
    - has every `<item>` description ending with the text disclosure;
    - has every `content:encoded` containing the disclosure;
    - contains no `new-feed-url` while `NEW_FEED_URL` is empty, and does contain it once that is set.
  - `g.KEEP_EPISODES == 30`.
- [ ] **Step 2: Run** `python tests/selfcheck.py`. Expected: FAIL.
- [ ] **Step 3: Implement**
  - `show_notes` drops the weather parameter and weather line.
  - `build_feed` iterates `public_episodes(history)`. It adds `itunes:owner` (`itunes:name` = SHOW_TITLE, `itunes:email` = CONTACT_EMAIL), and `itunes:new-feed-url` when `NEW_FEED_URL` is set. It appends `" " + TEXT_DISCLOSURE` to each description and `f"<p><i>{esc(TEXT_DISCLOSURE)}</i></p>"` to each `content:encoded`. It serialises with `ET.tostring` and inserts the stylesheet PI after the declaration.
  - `prune` trims history to `KEEP_EPISODES`, then deletes every `EPISODES/*.mp3` whose `episodes/<name>` is not a public episode's `file`.
  - `feed.xsl` is a small XSLT 1.0 stylesheet. It renders the channel title, cover, description and the "follow" note linking `index.html`, plus each item's title, date, `<audio controls src=enclosure/@url>` and `content:encoded` (with `disable-output-escaping="yes"`). Its inline CSS matches `index.html`.
- [ ] **Step 4: Run** `python tests/selfcheck.py && python tests/roster_check.py`. Expected: `OK`.
- [ ] **Step 5: Commit** `git add generate.py docs/feed.xsl docs/.nojekyll tests/ && git commit -m "Feed: owner email, disclosure, stylesheet, 30 episodes, public cut-over date"`

### Task 4: Landing page

**Files:**
- Create: `site.py`
- Modify: `generate.py` `main()`, which calls `site.write_index(public_episodes(history))` after `build_feed`
- Test: `tests/public_check.py`

**Interfaces:**
- Consumes: `public_episodes`, `esc`, `BASE_URL`, `SHOW_TITLE`, `SHOW_DESCRIPTION`, `TEXT_DISCLOSURE`, `CONTACT_EMAIL` from `generate`. These are passed in as arguments, not imported, to avoid a circular import.
- Produces:
  - `render_index(episodes: list[dict], base_url: str, show: dict) -> str`, where `show` = `{"title", "description", "disclosure", "email", "apple_url", "spotify_url"}`
  - `write_index(path: Path, html: str) -> None`

- [ ] **Step 1: Write failing tests.** `render_index` is called with one episode titled `<b>A & "B"</b>`, `base_url="https://x.test/ai-morning"` and empty apple/spotify URLs. Assert:
  - the output contains `&lt;b&gt;A &amp; &quot;B&quot;&lt;/b&gt;` and not `<b>A`;
  - it contains `<audio` with `src="https://x.test/ai-morning/episodes/…mp3"`;
  - it contains the feed URL `https://x.test/ai-morning/feed.xml` and the text disclosure;
  - it contains `pocketcasts.com`, `AntennaPod`, `Podcast Addict` and `YouTube Music`;
  - it contains no `Apple Podcasts` button and no `Spotify` button;
  - with `apple_url` set, an `Apple Podcasts` link appears;
  - it contains no `Chicago`;
  - it contains the line `Episodes stay online for 30 days.`

  Also assert that zero episodes renders the line `First episode coming soon.`
- [ ] **Step 2: Run.** Expected: FAIL (`site` is missing).
- [ ] **Step 3: Implement `site.py`**
  - The page is a single self-contained HTML file: inline CSS with light and dark modes via `prefers-color-scheme`, and a mobile-first layout with a 16px gutter.
  - **Header:** cover, title, description, disclosure.
  - **Latest episode:** title, date, `<audio controls preload="none">`.
  - **Follow block:**
    - a "Copy feed link" button (a few lines of JS using `navigator.clipboard`, with the URL also shown as text);
    - Pocket Casts `https://pocketcasts.com/follow/` + feed URL;
    - AntennaPod and Podcast Addict "add by RSS address" steps;
    - YouTube Music "Library → Podcasts → Add podcast → Add a podcast by RSS feed";
    - Apple and Spotify buttons, shown only when their URLs are set.
  - **Episode list:** title, date, audio and notes HTML. The notes come from our own `show_notes`, already escaped.
  - **Footer:** `Episodes stay online for 30 days.`, the corrections email as a `mailto:` link, and the disclosure.
  - `generate.py` reads `APPLE_URL` and `SPOTIFY_URL` via `env(…, "")`.
- [ ] **Step 4: Run** `python tests/selfcheck.py`. Expected: `OK`. Then render a preview from the current history, using a temporary `PUBLIC_FROM=""` and `BASE_URL`, into the scratchpad and open it with the browse skill at 390 px and 1280 px width to check the layout.
- [ ] **Step 5: Commit** `git add site.py generate.py tests/public_check.py && git commit -m "Landing page with player and follow-by-URL steps"`

### Task 5: Publish to the public repo, and the VPS watchdog

**Files:**
- Modify: `.github/workflows/daily.yml`, `tools/vps/ai-morning-catchup.sh`, `tests/selfcheck.py` (workflow assertions)
- Test: `tests/public_check.py` (workflow text checks); `bash -n` on the script

- [ ] **Step 1: Write failing tests** on the workflow text:
  - it contains `repository: AutomAIton/ai-morning`, `ssh-key: ${{ secrets.SITE_DEPLOY_KEY }}`, `if: always()` on the mirror step, and `rsync -a --delete --exclude .git docs/ site/`;
  - the `Build episode` env has no `LISTENER_NAME`, but adds `PUBLIC_FROM`, `NEW_FEED_URL`, `APPLE_URL` and `SPOTIFY_URL` from `vars`;
  - `ai-morning-catchup.sh` reads `automaiton.github.io/ai-morning/feed.xml` and no longer reads `raw.githubusercontent.com`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement**
  - **Mirror step** (runs after Publish, `if: always()`):
    - `actions/checkout` (same pinned SHA) with `repository: AutomAIton/ai-morning`, `ssh-key` and `path: site`;
    - `rsync -a --delete --exclude .git docs/ site/`;
    - commit and push if anything changed (`Site <date>`).
  - **Catch-up script:** check `curl -fsS https://automaiton.github.io/ai-morning/feed.xml | grep -q "ai-morning-$today"` (the public feed; no token needed). The `REPO` used for dispatch stays the generator repo.
- [ ] **Step 4: Run** `python tests/selfcheck.py` and `bash -n tools/vps/ai-morning-catchup.sh`. Expected: `OK` and no syntax error.
- [ ] **Step 5: Commit** `git add .github/workflows/daily.yml tools/vps/ai-morning-catchup.sh tests/ && git commit -m "Mirror docs to the public site repo; watchdog reads the public feed"`

### Task 6: Docs and log

- [ ] Rewrite `README.md` for the new setup:
  - this repo is the private generator, and the public site lives at `AutomAIton/ai-morning`;
  - list the variables `PUBLIC_FROM`, `NEW_FEED_URL`, `APPLE_URL`, `SPOTIFY_URL`, `CONTACT_EMAIL` and the secret `SITE_DEPLOY_KEY`;
  - the voices are Chirp only;
  - 30 episodes are kept.
- [ ] Add settled rows to `feedback/LOG.md` dated 2026-12-04:
  - weather dropped;
  - AI disclosure, spoken and in the notes;
  - Chirp only (replaces the edge-tts/gTTS fallback decisions of 11-18 and 11-22);
  - 30 episodes;
  - contact `aimorning.podcast@proton.me`;
  - new site repo.
- [ ] Run `python tests/selfcheck.py`, then commit the two files.

### Ops (each needs the operator's yes at the time; nothing here runs inside the tasks)
1. **Create the public repo.** `gh repo create AutomAIton/ai-morning --public`, push a first commit holding the current `docs/` minus episodes from before `PUBLIC_FROM`, enable Pages (`main`, root).
2. **Deploy key.** `ssh-keygen` into the scratchpad. `gh repo deploy-key add --allow-write -R AutomAIton/ai-morning`. `gh secret set SITE_DEPLOY_KEY -R AutomAIton/amf-1cfbea55`. Delete the local key files.
3. **Variables.**
   - `BASE_URL=https://automaiton.github.io/ai-morning`
   - `PUBLIC_FROM=<first de-personalised episode date>`
   - `NEW_FEED_URL=https://automaiton.github.io/ai-morning/feed.xml`
   - delete `LISTENER_NAME`
4. **Push the code** to the generator repo. The next scheduled run makes the first public episode.
5. **Deploy the watchdog.** Copy `ai-morning-catchup.sh` to the VPS (vps-access skill).
6. **Gate A.** The operator runs the four checks from the chat of 2026-12-04.
7. **Seven days after step 4.** Make `amf-1cfbea55` private, then remove `NEW_FEED_URL`. Queue this as a handoff.

## Verification (whole branch)
- `python tests/selfcheck.py` prints `OK`.
- `curl -sI https://automaiton.github.io/ai-morning/` returns 200.
- `curl -s -r 0-1 -o NUL -w "%{http_code}" <latest mp3>` returns 206.
- The feed passes castfeedvalidator.com.
- `git ls-files` in `AutomAIton/ai-morning` lists only the allowed files.
