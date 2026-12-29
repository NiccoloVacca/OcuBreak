"""Only one copy of OcuBreak runs at a time.

The first copy listens on 127.0.0.1 on a free port and writes the port to a
file. A second launch connects to that port, asks the first copy to show its
widget, and exits.
"""

from __future__ import annotations

import queue
import socket
import threading
from pathlib import Path

HOST = "127.0.0.1"
SHOW_REQUEST = b"show"


class Instance:
    def __init__(self, port_file: Path) -> None:
        self.port_file = port_file
        self.requests: queue.Queue[str] = queue.Queue()
        self._server: socket.socket | None = None

    def ask_running_instance_to_show(self) -> bool:
        """True if another copy is running and has been asked to show its widget."""
        try:
            port = int(self.port_file.read_text(encoding="ascii").strip())
        except (OSError, ValueError):
            return False
        try:
            with socket.create_connection((HOST, port), timeout=1) as conn:
                conn.sendall(SHOW_REQUEST)
            return True
        except OSError:
            return False  # stale port file: nothing is listening there

    def become_primary(self) -> None:
        """Start listening for requests from later launches."""
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind((HOST, 0))
        server.listen(5)
        self._server = server
        self.port_file.parent.mkdir(parents=True, exist_ok=True)
        self.port_file.write_text(str(server.getsockname()[1]), encoding="ascii")
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self) -> None:
        assert self._server is not None
        while True:
            try:
                conn, _address = self._server.accept()
            except OSError:
                return  # the server was closed
            with conn:
                data = conn.recv(64)
            if data.strip() == SHOW_REQUEST:
                self.requests.put("show")

    def release(self) -> None:
        if self._server is not None:
            self._server.close()
            self._server = None
        self.port_file.unlink(missing_ok=True)
