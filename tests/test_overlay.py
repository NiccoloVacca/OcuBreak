import json

from ocubreak import config as config_mod
from ocubreak.overlay import OverlaySpec, emergency_combo_pressed, parse_spec
from ocubreak.schedule import overlay_spec
from ocubreak.timers import BreakKind


def test_spec_round_trips_through_json():
    spec = {
        "title": "Pausa obbligatoria",
        "message": "Alzati.",
        "seconds": 300,
        "text_color": "#FFFFFF",
        "background_color": "#000000",
        "background": "",
    }
    assert parse_spec(json.dumps(spec)) == OverlaySpec(**spec)


def test_mandatory_spec_uses_the_mandatory_title():
    spec = overlay_spec(BreakKind.MANDATORY, config_mod.Config(), 300)
    assert spec["title"] == "Pausa obbligatoria"
    assert spec["seconds"] == 300


def test_advisory_spec_mentions_the_duration_in_the_message():
    spec = overlay_spec(BreakKind.ADVISORY, config_mod.Config(), 20)
    assert spec["title"] == "Pausa consigliata"
    assert "20 secondi" in spec["message"]


def test_spec_takes_colors_and_background_from_the_config():
    cfg = config_mod.Config()
    cfg.lock.background_color = "#123456"
    cfg.lock.background = "sfondo.png"
    spec = overlay_spec(BreakKind.MANDATORY, cfg, 60)
    assert spec["background_color"] == "#123456"
    assert spec["background"] == "sfondo.png"


def test_emergency_combo_is_never_pressed_outside_windows():
    # On Linux the keyboard state is not read yet, so the combo never counts.
    assert emergency_combo_pressed() is False
