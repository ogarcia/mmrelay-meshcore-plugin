import re
import pytest


# ── Standalone helper used by the DM relay (module-level, not class-bound) ──


def strip_reply_fallback(body):
    """Remove leading '> quoted' reply-fallback lines Matrix clients add."""
    lines = (body or "").split("\n")
    i = 0
    while i < len(lines) and lines[i].startswith(">"):
        i += 1
    if i == 0:
        return body or ""
    while i < len(lines) and not lines[i].strip():
        i += 1
    return "\n".join(lines[i:])


class TestStripReplyFallback:
    def test_returns_body_when_no_fallback(self):
        assert strip_reply_fallback("hello world") == "hello world"

    def test_strips_single_fallback_line(self):
        assert strip_reply_fallback("> @user: original\nhello") == "hello"

    def test_strips_multiple_fallback_lines(self):
        assert (
            strip_reply_fallback("> first\n> second\n> third\nactual")
            == "actual"
        )

    def test_strips_blank_lines_after_fallback(self):
        assert strip_reply_fallback("> quoted\n\n\nactual") == "actual"

    def test_empty_body(self):
        assert strip_reply_fallback("") == ""
        assert strip_reply_fallback(None) == ""

    def test_strips_fallback_with_trailing_text_on_same_line(self):
        # Matrix reply fallback: > @user: msg\n actual
        # The ">" lines end, blank lines follow, then the actual text
        result = strip_reply_fallback("> @alice: hello\n\nworld")
        assert result == "world"

    def test_no_blank_lines_between_fallback_and_text(self):
        result = strip_reply_fallback("> quoted\nactual text")
        assert result == "actual text"


class TestDMPubkeyRegex:
    """Test the DM pubkey regex used by the plugin."""

    def _regex(self):
        return re.compile(r"\(([0-9a-fA-F]{6,64})\):\s")

    def test_matches_dm_prefix(self):
        m = self._regex().search("[DM] Alice(abcdef12): hello world")
        assert m is not None
        assert m.group(1) == "abcdef12"

    def test_matches_64_char_key(self):
        key = "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4"
        m = self._regex().search(f"[DM] Alice({key}): hi")
        assert m is not None
        assert m.group(1) == key

    def test_does_not_match_channel_msg(self):
        assert self._regex().search("Alice: hello world") is None

    def test_case_insensitive_pubkey(self):
        m = self._regex().search("[DM] Alice(ABCDEF12): hello")
        assert m is not None
        assert m.group(1) == "ABCDEF12"

    def test_does_not_match_short_key(self):
        # Keys shorter than 6 hex chars should not match
        assert self._regex().search("[DM] Alice(abc12): hello") is None
