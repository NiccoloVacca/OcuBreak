import random

import pytest

from ocubreak import config as config_mod
from ocubreak.images import cover
from ocubreak.schedule import overlay_spec
from ocubreak.settings_model import from_form, to_form
from ocubreak.tips import TIPS, animation_path, choose_tip
from ocubreak.timers import BreakKind


def test_the_same_tip_is_never_shown_twice_in_a_row():
    rng = random.Random(1)
    previous = None
    for _ in range(2000):
        current = choose_tip(previous, rng)
        assert current != previous
        previous = current


def test_every_tip_appears_over_time():
    rng = random.Random(2)
    seen, previous = set(), None
    for _ in range(500):
        previous = choose_tip(previous, rng)
        seen.add(previous)
    assert seen == set(range(len(TIPS)))


def test_text_only_tip_has_no_animation_file():
    text_only = next(tip for tip in TIPS if not tip.animation)
    assert animation_path(text_only) == ""


def test_animated_tips_point_to_existing_gifs():
    from pathlib import Path

    for tip in TIPS:
        if tip.animation:
            assert Path(animation_path(tip)).exists(), tip.animation


def test_custom_advisory_message_replaces_the_standard_one():
    cfg = config_mod.Config(advisory=config_mod.Advisory(message="Look out of the window."))
    assert overlay_spec(BreakKind.ADVISORY, cfg, 20)["message"] == "Look out of the window."


def test_empty_custom_message_keeps_the_standard_one():
    cfg = config_mod.Config(advisory=config_mod.Advisory(message="   "))
    assert "20 seconds" in overlay_spec(BreakKind.ADVISORY, cfg, 20)["message"]


def test_tip_fields_are_filled_when_a_tip_is_given():
    spec = overlay_spec(BreakKind.ADVISORY, config_mod.Config(), 20, tip=TIPS[1])
    assert spec["tip_title"] == "Finger focus"
    assert spec["tip_animation"].endswith("finger.gif")


def test_no_tip_fields_without_a_tip():
    spec = overlay_spec(BreakKind.MANDATORY, config_mod.Config(), 300)
    assert spec["tip_title"] == "" and spec["tip_animation"] == ""


def test_message_longer_than_the_limit_is_rejected():
    form = to_form(config_mod.Config())
    form["advisory_message"] = "x" * (config_mod.MAX_MESSAGE_LENGTH + 1)
    with pytest.raises(config_mod.ConfigError):
        from_form(form)


def test_message_survives_a_save_and_load(tmp_path):
    path = tmp_path / "config.toml"
    cfg = config_mod.Config(advisory=config_mod.Advisory(message="Breathe slowly."))
    path.write_text(config_mod.dumps(cfg), encoding="utf-8")
    assert config_mod.load(path).advisory.message == "Breathe slowly."


def test_cover_fills_the_screen_without_distortion():
    PIL = pytest.importorskip("PIL.Image")
    picture = PIL.new("RGB", (1600, 900), (10, 20, 30))  # 16:9
    out = cover(picture, 1024, 768)                       # 4:3 screen
    assert out.size == (1024, 768)


def test_cover_keeps_the_proportions_of_the_picture():
    PIL = pytest.importorskip("PIL.Image")
    picture = PIL.new("RGB", (400, 200), (10, 20, 30))    # 2:1
    out = cover(picture, 300, 300)
    assert out.size == (300, 300)
    # the picture was scaled by 1.5 (height), so the crop keeps its centre
    assert out.getpixel((150, 150)) == (10, 20, 30)
