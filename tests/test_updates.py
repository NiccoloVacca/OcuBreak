import io
import json

from ocubreak import updates


def test_versions_compare_numerically():
    assert updates.parse_version("v0.1.10") == (0, 1, 10)
    assert updates.is_newer("0.1.3", "0.1.2")
    assert updates.is_newer("0.10.0", "0.9.9")  # not a string comparison
    assert not updates.is_newer("0.1.2", "0.1.2")
    assert not updates.is_newer("0.1.1", "0.1.2")


def test_latest_release_reads_tag_and_page(monkeypatch):
    body = json.dumps({"tag_name": "v0.1.3", "html_url": "https://github.com/niccolovacca/ocubreak/releases/tag/v0.1.3"})

    def fake_open(request, timeout):
        assert timeout == updates.TIMEOUT_SECONDS
        assert request.full_url == updates.API_URL
        return io.BytesIO(body.encode("utf-8"))

    release = updates.latest_release(opener=fake_open)
    assert release == updates.Release(version="0.1.3", url="https://github.com/niccolovacca/ocubreak/releases/tag/v0.1.3")


def test_offline_or_broken_answers_give_none():
    def offline(request, timeout):
        raise OSError("no network")

    assert updates.latest_release(opener=offline) is None
    assert updates.latest_release(opener=lambda r, timeout: io.BytesIO(b"not json")) is None
    bad = json.dumps({"tag_name": "v1", "html_url": "http://insecure.example"}).encode()
    assert updates.latest_release(opener=lambda r, timeout: io.BytesIO(bad)) is None


def test_update_check_is_on_by_default_and_follows_the_settings_form():
    from ocubreak import settings_model
    from ocubreak.config import Config

    cfg = Config()
    assert cfg.advanced.check_updates is True
    form = settings_model.to_form(cfg)
    form["check_updates"] = False
    assert settings_model.from_form(form).advanced.check_updates is False


def test_current_version_matches_the_package_or_is_none():
    import ocubreak

    expected = getattr(ocubreak, "__version__", None)
    assert updates.current_version() == (None if expected is None else str(expected))
