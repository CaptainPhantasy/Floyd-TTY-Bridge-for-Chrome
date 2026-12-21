"""Unit tests for the OSC parser and the pty_to_chrome byte handling.

    python3 -m pytest tests/test_osc_parser.py
"""
import importlib.util
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "extension"))
spec = importlib.util.spec_from_file_location("native_host", ROOT / "extension" / "native_host.py")
native_host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native_host)

OSC = native_host.OSCParser
ESC, BEL, ST = "\x1b", "\x07", "\x1b\\"


def drain(parser, text):
    """Feed text one char at a time like pty_to_chrome does; return (output, oscs)."""
    out, oscs = "", []
    for ch in text:
        emitted, osc = parser.feed(ch)
        assert emitted is not None
        out += emitted
        if osc:
            oscs.append(osc)
    return out, oscs


def test_bel_terminated_command_is_consumed_and_surrounding_text_passes_through():
    parser = OSC()
    out, oscs = drain(parser, "before" + ESC + "]7701;" + json.dumps({"tool": "click", "args": {"x": 1}}) + BEL + "after")
    assert out == "beforeafter"
    assert oscs == [("command", {"tool": "click", "args": {"x": 1}})]
    assert ESC not in out and BEL not in out


def test_st_terminated_response_does_not_swallow_the_next_character():
    parser = OSC()
    out, oscs = drain(parser, ESC + "]7702;" + json.dumps({"ok": True}) + ST + "X")
    assert out == "X"
    assert oscs == [("response", {"ok": True})]


def test_other_escape_sequences_pass_through_untouched():
    parser = OSC()
    out, oscs = drain(parser, "a" + ESC + "[A" + "b" + ESC + "]0;title" + BEL + "c")
    assert out == "a" + ESC + "[Abc"
    assert oscs == []


def test_double_escape_releases_the_first_and_opens_an_osc_with_the_second():
    parser = OSC()
    out, oscs = drain(parser, ESC + ESC + "]7701;" + json.dumps({"tool": "t"}) + BEL)
    assert out == ESC
    assert oscs == [("command", {"tool": "t"})]


def test_lone_escape_at_end_of_stream_is_held_then_released():
    parser = OSC()
    assert parser.feed(ESC) == ("", None)
    assert parser.feed("z") == (ESC + "z", None)


def test_oversized_osc_body_resets_so_later_text_passes():
    # Existing contract (tests/test_native_host.py::test_osc_parser_osc_overflow_resets_state):
    # the overflow guard drops the body and resets, so subsequent output flows.
    parser = OSC()
    native_host.OSC_MAX_BODY = 16
    try:
        out, oscs = drain(parser, ESC + "]7701;" + "x" * 40 + BEL + "tail")
    finally:
        native_host.OSC_MAX_BODY = 256 * 1024
    assert out.endswith("tail")
    assert oscs == []


def test_lone_st_outside_an_osc_is_consumed():
    # Existing contract: a stray ST (ESC \) after a completed sequence terminates
    # nothing and is consumed rather than shown.
    parser = OSC()
    out, oscs = drain(parser, ESC + "]7701;" + json.dumps({"id": "first"}) + BEL + "noise" + ST + "Z")
    assert out == "noiseZ"
    assert oscs == [("command", {"id": "first"})]
