"""Entry point: `ocubreak` or `python -m ocubreak`."""

from __future__ import annotations

import sys

from . import config as config_mod


def main() -> int:
    try:
        cfg = config_mod.load()
    except config_mod.ConfigError as exc:
        print(f"Configurazione non valida: {exc}", file=sys.stderr)
        return 1

    from .app import App  # imported here so the tests do not need Tk

    App(cfg).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
