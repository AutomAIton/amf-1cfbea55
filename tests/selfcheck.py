"""Offline self-check for the listener-feedback settings in generate.py. No network, no API.

Run:  python tests/selfcheck.py      (prints OK, or fails on the first broken assertion)
Each check maps to a settled decision in feedback/LOG.md.
"""
import os
import sys
from pathlib import Path

for k in ("TARGET_MINUTES", "MAX_MINUTES", "WORDS_PER_MINUTE"):
    os.environ.pop(k, None)
os.environ["TARGET_MINUTES"] = ""  # CI passes an empty repo variable; must fall back to the default
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate as g  # noqa: E402

# Units: metric only (2026-11-17)
assert "Celsius" in g.SYSTEM_PROMPT and "kilomet" in g.SYSTEM_PROMPT
assert "Never say Fahrenheit" in g.SYSTEM_PROMPT
# Weather segment dropped for the public show (2026-12-04): see public_check.py
# Specifics: name exact model, tools, skills in AI-build stories (2026-11-23)
assert "name the exact model, tools, skills and versions" in g.SYSTEM_PROMPT
# Length: 11 real minutes at the measured pace, 15-minute hard stop (2026-11-17)
assert (g.WPM, g.TARGET_MINUTES, g.MAX_MINUTES) == (165, 11, 15), (g.WPM, g.TARGET_MINUTES, g.MAX_MINUTES)
assert f"never more than {15 * 165} words" in g.SYSTEM_PROMPT
# Show notes: an empty day must not break the build
empty = {"engineering": [], "security": []}
assert g.show_notes({}, empty) == ""
# Scheduling: GitHub drops scheduled runs, so attempts must span the whole day (2026-11-18)
import glob, re  # noqa: E402
wf = open(Path(__file__).resolve().parent.parent / ".github/workflows/daily.yml", encoding="utf-8").read()  # by name: ci.yml/guard.yml sort first
hours = sorted(int(m.group(1)) for m in re.finditer(r'cron: "\d+ (\d+) \* \* \*"', wf))
assert len(hours) >= 10 and hours[-1] >= 22 and hours[0] <= 10, hours
assert max(b - a for a, b in zip(hours, hours[1:])) <= 2, hours  # no gap over 2 h
# 2026-12-07: protected main accepts the episode push only from the bypass deploy key, not GITHUB_TOKEN
first_checkout = wf.split("actions/checkout@", 1)[1].split("- uses:", 1)[0]
assert "ssh-key: ${{ secrets.PUBLISH_DEPLOY_KEY }}" in first_checkout, "the main checkout must carry PUBLISH_DEPLOY_KEY"
assert "persist-credentials: false" not in first_checkout, "Publish/Mirror reuse the checkout's SSH credentials"
assert "PUBLISH_DEPLOY_KEY secret is not set" in wf, "a missing key must fail loudly, not as a bare GH006"
# Script quality + ending (2026-11-18): natural language kept, plain wording, one Try this, key terms
assert '"Try this"' in g.SYSTEM_PROMPT and "skip the segment" in g.SYSTEM_PROMPT
assert "without stopping to decode" in g.SYSTEM_PROMPT and "playful is welcome" in g.SYSTEM_PROMPT
assert "Do not stop to define terms" in g.SYSTEM_PROMPT
assert not any("practical thing" in s for s in g.SIGNOFFS)
# Private project context stays out of the repo and, when set, never narrows story choice
assert g.LISTENER_CONTEXT == "" and "About the listener" not in g.SYSTEM_PROMPT
assert "LISTENER_CONTEXT" in wf and "Never choose or drop stories" in open(Path(g.__file__), encoding="utf-8").read()
ctx = "I am building an agentic operating system that wraps around my business"
leaky = [("ANDREW", "You said you are building an agentic operating system that wraps around everything."), ("AVA", "Nice and clean.")]
assert g.drop_leaks(leaky, ctx) == [("AVA", "Nice and clean.")]
assert g.drop_leaks(leaky, "") == leaky
assert "never repeat this description" not in g.SYSTEM_PROMPT  # only present when LISTENER_CONTEXT is set
assert "must never repeat this description" in open(Path(g.__file__), encoding="utf-8").read()
# Voices: Chirp only since 2026-12-04 (edge-tts/gTTS fallbacks removed): see public_check.py
# 2026-11-22: Google Chirp 3 HD is the primary voice when a key is set; two distinct Chirp voices
assert g.GOOGLE_VOICE_A.startswith("en-US-Chirp3-HD-") and g.GOOGLE_VOICE_B.startswith("en-US-Chirp3-HD-") and g.GOOGLE_VOICE_A != g.GOOGLE_VOICE_B
assert (g.GOOGLE_VOICE_A, g.GOOGLE_VOICE_B) == ("en-US-Chirp3-HD-Charon", "en-US-Chirp3-HD-Aoede")  # listener pick 2026-11-22
assert "GOOGLE_TTS_API_KEY" in wf, "workflow must pass the Google key"
# 2026-11-22: no "my turn" handovers
assert 'Never say "my turn"' in g.SYSTEM_PROMPT
# VPS catch-up trigger exists, targets this repo's workflow, alerts after 09:00 and caps starts (2026-11-18)
cu = (Path(__file__).resolve().parent.parent / "tools" / "vps" / "ai-morning-catchup.sh").read_text(encoding="utf-8")
assert "amf-1cfbea55" in cu and "workflows/daily.yml/dispatches" in cu
assert "ALERT_HOUR=9" in cu and "MAX_STARTS=3" in cu and '"name":"ai-morning-episode"' in cu
# 2026-11-19 feedback: weather retries, stand-alone practical Try this, no short episodes, security fallback
assert "stand alone" in g.SYSTEM_PROMPT and "start today" in g.SYSTEM_PROMPT and "two or three sentences" in g.SYSTEM_PROMPT
assert "Never assume the listener remembers" in g.SYSTEM_PROMPT and "Never finish under" in g.SYSTEM_PROMPT
assert g.security_is_thin({"infosec": {"status": "no new issue since the last episode"}}, {"security": []})
assert not g.security_is_thin({"infosec": {"status": "ok"}}, {"security": []})
assert not g.security_is_thin({}, {"security": [{"title": "x"}]})
_p = {"opening": "o", "tone": "t", "dynamic": "d", "signoff": "s", "security_topic": g.SECURITY_EVERGREEN[0]}
_now = __import__("datetime").datetime(2026, 11, 19, 7, 0)
assert "SECURITY FALLBACK" in g.build_prompt(_now, {}, {"engineering": [], "security": []}, _p, {"episodes": []})
assert "SECURITY FALLBACK" not in g.build_prompt(_now, {}, {"engineering": [], "security": []}, {k: v for k, v in _p.items() if k != "security_topic"}, {"episodes": []})
# 2026-11-20 feedback: Try this follows the listener's private stack (repo variable, never committed)
_src = open(Path(g.__file__), encoding="utf-8").read()
assert g.LISTENER_STACK == "" and "Listener's stack" not in g.SYSTEM_PROMPT
assert "LISTENER_STACK" in wf and "one Try this item must be about it" in _src and "never list it" in _src
_ls = g.LISTENER_STACK; g.LISTENER_STACK = "PostgreSQL, Python packages, Node.js and npm, Docker containers"
assert g.drop_leaks([("A", "I run PostgreSQL, Python packages, Node.js and npm, Docker containers."), ("B", "PostgreSQL 19 shipped today.")]) == [("B", "PostgreSQL 19 shipped today.")]
g.LISTENER_STACK = _ls
# 2026-11-26: repo variables print in clear in the public Actions log, so private values are secrets only
for _k in ("LISTENER_CONTEXT", "LISTENER_STACK"):
    assert f"secrets.{_k}" in wf and f"vars.{_k}" not in wf, _k
# 2026-11-21 feedback: Try this is a block of two or three short items, with more room
assert "two or three short items" in g.SYSTEM_PROMPT and "two or three practical things" in g.SYSTEM_PROMPT
assert f"{13 * g.WPM} words is ideal" in g.SYSTEM_PROMPT and g.MAX_MINUTES == 15
# 2026-11-22: Google usage is logged per run so a charge can be seen coming
assert g.TTS_FREE_MONTHLY_CHARS == 1_000_000 and callable(g.log_tts_usage) and "tts-usage.csv" in open(Path(g.__file__), encoding="utf-8").read()
assert "last line of the episode is always a plain goodbye" in g.SYSTEM_PROMPT and "no slogans" in g.SYSTEM_PROMPT
assert not any(s.startswith("End with a one-line recap") for s in g.SIGNOFFS)
# 2026-12-10: commands keep their underscore in the script ("s_client" was published as "sclient")
assert g.clean("Run `openssl s_client` with _real_ care") == "Run openssl s_client with real care"
assert g.speakable("openssl s_client, ANTHROPIC_API_KEY") == "openssl s client, ANTHROPIC API KEY"
assert g.drop_leaks([("A", "Set ZZPROJ_API_KEY first.")], "", g.R.Guard(["zzproj"], [])) == []
import builder_check  # noqa: E402,F401  private roster builder (2026-11-26)
import roster_check  # noqa: E402,F401  private roster: builder, verdicts, public-surface guards (2026-11-26)
import public_check  # noqa: E402,F401  public show (2026-12-04)
print("OK")
