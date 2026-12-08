import socket

import pytest

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class OutboundNetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def block_outbound_network(monkeypatch: pytest.MonkeyPatch) -> None:
    real_connect = socket.socket.connect

    def guarded_connect(self: socket.socket, address: object) -> None:
        host = address[0] if isinstance(address, tuple) else str(address)
        if host not in LOCAL_HOSTS and not str(host).startswith("/"):
            raise OutboundNetworkBlocked(f"outbound connection to {host} blocked in tests")
        return real_connect(self, address)  # type: ignore[arg-type]

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
