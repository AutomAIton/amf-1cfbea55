# AI Morning

A public daily two-host podcast on AI, written by AI (Claude) and read by synthetic voices (Google Cloud TTS).
This repo is the **generator**. The public site (landing page, feed, audio) lives in
[`AutomAIton/ai-morning`](https://github.com/AutomAIton/ai-morning), served by GitHub Pages at
https://automaiton.github.io/ai-morning/.

Every morning GitHub Actions:

1. gathers TLDR AI and TLDR InfoSec, new posts from AI engineering blogs (Simon Willison, OpenAI, Anthropic,
   Latent Space) and AI security blogs (Embrace The Red, Simon Willison's prompt-injection tag);
2. makes one Claude API call that writes a ~11-minute script for two hosts, Andrew and Ava, with a spoken
   AI disclosure near the top;
3. voices each line with Google Cloud Chirp 3 HD (no fallback voices: a turn Google cannot voice is dropped,
   and more than two failed turns fail the run);
4. writes `docs/feed.xml`, `docs/index.html` (landing page) and the MP3 into `docs/`, commits them here, then
   mirrors `docs/` into the public site repo.

## Settings

Secrets: `ANTHROPIC_API_KEY`, `GOOGLE_TTS_API_KEY`, `SITE_DEPLOY_KEY` (write deploy key of the site repo),
plus the private `LISTENER_CONTEXT`, `LISTENER_STACK`, `LISTENER_ROSTER` and the Telegram pair.

Variables:
- `BASE_URL`: the public site URL, no trailing slash.
- `PUBLIC_FROM`: the date of the first public episode (YYYY-MM-DD). Required; older, personalised episodes never
  reach the feed or page.
- `NEW_FEED_URL`: set only while moving subscribers from an old feed address.
- `APPLE_URL`, `SPOTIFY_URL`: directory links shown on the page once listed. Set the defaults in `generate.py`: the publish step does not pass these variables.
- Optional: `CONTACT_EMAIL` (default the show's address), `CLAUDE_MODEL`, `TARGET_MINUTES`, `TLDR_TOPICS`.

Feeds are the `FEEDS` list at the top of `generate.py`.

## Listener feedback

`feedback/` holds the loop: `SESSION.md` (the interview procedure, which queues the next session), `LOG.md`
(settled decisions, read first), one `<date>-session.md` per interview. `python tests/selfcheck.py` checks that
the settled decisions are still in the code.

## Run by hand

```
pip install -r requirements.txt
python generate.py --sources-only          # what was gathered; free
python generate.py --force --no-audio      # writes only the script; one API call
```

Actions > Daily episode > Run workflow (tick "Rebuild") rebuilds today's episode.

## Notes

- The site and feed are public; the feed has had no `itunes:block` since 2026-12-07.
- The episode stays generic about the listener: private context, stack and roster only steer the Try this
  segment, and `drop_leaks` / the roster guard drop any turn that would reveal them.
- Scraped text is passed to Claude as untrusted data inside `<source_data>`; the model has no tools. Show-note
  links are kept only when they are http(s).
- If Claude declines (a security story can trip a safety filter) the request falls back to another model; if
  that also declines, the episode is rebuilt without the security segment.
- The last 30 episodes are kept.
- A failed run emails the repo owner. The VPS watchdog (`tools/vps/ai-morning-catchup.sh`) starts a missed
  build and alerts at 09:00 Central if the public feed has no episode for today.
