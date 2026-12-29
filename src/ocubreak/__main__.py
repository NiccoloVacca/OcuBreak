"""Entry point: `ocubreak` or `python -m ocubreak`."""

from __future__ import annotations

import sys

from . import config as config_mod
from .instance import Instance
from .platforms import is_windows


def main() -> int:
    try:
        cfg = config_mod.load()
    except config_mod.ConfigError as exc:
        print(f"Configurazione non valida: {exc}", file=sys.stderr)
        return 1

    instance = Instance(config_mod.default_config_path().with_name("instance.port"))
    if instance.ask_running_instance_to_show():
        return 0  # the running copy has shown its widget

    if is_windows():
        from .platforms import windows

        windows.install_start_menu_entry()  # keeps the Start menu entry up to date

    from .app import App  # imported here so the tests do not need Tk

    instance.become_primary()
    try:
        App(cfg, instance).run()
    finally:
        instance.release()
    return 0


if __name__ == "__main__":
    sys.exit(main())
