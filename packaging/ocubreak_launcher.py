"""Entry script used by PyInstaller to build OcuBreak.exe.

PyInstaller needs a plain script, not a module inside the package.
"""

import sys

from ocubreak.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
