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
