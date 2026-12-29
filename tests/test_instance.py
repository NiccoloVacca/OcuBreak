from ocubreak.instance import Instance


def test_first_copy_has_nothing_to_ask(tmp_path):
    first = Instance(tmp_path / "instance.port")
    assert first.ask_running_instance_to_show() is False


def test_second_launch_asks_the_first_copy_to_show_the_widget(tmp_path):
    port_file = tmp_path / "instance.port"
    first = Instance(port_file)
    first.become_primary()
    try:
        second = Instance(port_file)
        assert second.ask_running_instance_to_show() is True
        assert first.requests.get(timeout=2) == "show"
    finally:
        first.release()


def test_stale_port_file_is_ignored(tmp_path):
    port_file = tmp_path / "instance.port"
    port_file.write_text("1", encoding="ascii")  # nothing listens on port 1
    assert Instance(port_file).ask_running_instance_to_show() is False


def test_release_removes_the_port_file(tmp_path):
    port_file = tmp_path / "instance.port"
    instance = Instance(port_file)
    instance.become_primary()
    assert port_file.exists()
    instance.release()
    assert not port_file.exists()
