from ocubreak.config import Advanced, Config, dumps, load


def test_idle_detection_is_on_by_default():
    assert Config().advanced.idle_detection is True


def test_idle_detection_can_be_turned_off_and_survives_a_save(tmp_path):
    path = tmp_path / "config.toml"
    cfg = Config(advanced=Advanced(idle_detection=False))
    path.write_text(dumps(cfg), encoding="utf-8")
    assert load(path).advanced.idle_detection is False
