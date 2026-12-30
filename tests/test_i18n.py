import pytest

from ocubreak.config import Config, dumps, load
from ocubreak.i18n import STRINGS, language, set_language, t, translate_timer_error
from ocubreak.schedule import overlay_spec
from ocubreak.timers import BreakKind


@pytest.fixture(autouse=True)
def restore_english():
    yield
    set_language("en")


def test_english_is_the_default():
    set_language("en")
    assert language() == "en"
    assert t("widget.mandatory") == "Mandatory"


def test_italian_texts_are_used_after_switching():
    set_language("it")
    assert t("widget.mandatory") == "Obbligatoria"
    assert t("menu.mandatory_in", time="00:05:00") == "Pausa obbligatoria tra: 00:05:00"


def test_unknown_language_falls_back_to_english():
    set_language("fr")
    assert language() == "en"


def test_every_key_has_both_languages():
    for key, texts in STRINGS.items():
        assert set(texts) == {"en", "it"}, key


def test_overlay_text_follows_the_configured_language():
    cfg = Config()
    cfg.interface.language = "it"
    assert overlay_spec(BreakKind.MANDATORY, cfg, 300)["title"] == "Pausa obbligatoria"


def test_timer_errors_are_translated():
    set_language("it")
    assert translate_timer_error("a break is already running") == "C'è già una pausa in corso."
    assert "tra 1 e 2" not in translate_timer_error("postpone must be between 60 s and 900 s")
    assert translate_timer_error("postpone must be between 60 s and 900 s").startswith("Il rinvio deve essere tra 60 e 900")


def test_language_is_saved_and_loaded(tmp_path):
    path = tmp_path / "config.toml"
    cfg = Config()
    cfg.interface.language = "it"
    path.write_text(dumps(cfg), encoding="utf-8")
    assert load(path).interface.language == "it"


def test_invalid_language_in_the_file_is_rejected(tmp_path):
    from ocubreak.config import ConfigError

    path = tmp_path / "config.toml"
    path.write_text('[interface]\nlanguage = "fr"\n', encoding="utf-8")
    with pytest.raises(ConfigError):
        load(path)
