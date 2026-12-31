from __future__ import annotations

import socket

import pytest

import model_server


def _occupied_port() -> tuple[socket.socket, int]:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    return sock, int(sock.getsockname()[1])


def test_make_server_raises_when_port_in_use() -> None:
    sock, port = _occupied_port()
    try:
        with pytest.raises(OSError):
            model_server._make_server("127.0.0.1", port, "normal")
    finally:
        sock.close()


def test_run_forever_returns_nonzero_when_port_in_use(capsys: pytest.CaptureFixture[str]) -> None:
    sock, port = _occupied_port()
    try:
        assert model_server.run_forever(port=port) == 1
    finally:
        sock.close()
    out = capsys.readouterr().out
    assert "启动失败" in out
    assert "serve --port" in out
