"""What holds for every test: no network, and no program started."""

import socket
import subprocess

import pytest


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """A test that tries to reach another computer, or to run `gh`, fails."""

    def refuse(*args, **kwargs):
        raise RuntimeError("A test tried to use the network or to start a program.")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(subprocess, "run", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
