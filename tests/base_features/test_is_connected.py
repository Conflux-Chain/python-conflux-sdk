import pytest
from web3.exceptions import ProviderConnectionError
from web3.providers.base import BaseProvider

from conflux_web3 import Web3


class _StubProvider(BaseProvider):
    def __init__(self, response=None, exc=None):
        super().__init__()
        self._response = response
        self._exc = exc

    def make_request(self, method, params):
        if self._exc is not None:
            raise self._exc
        return self._response


def test_is_connected_returns_true_on_valid_jsonrpc_response():
    w3 = Web3(
        _StubProvider({"jsonrpc": "2.0", "id": 1, "result": "conflux-rust/v3.2.0"}),
        cns=None,
    )
    assert w3.is_connected() is True
    assert w3.is_connected(show_traceback=True) is True


def test_is_connected_os_error_respects_show_traceback():
    w3 = Web3(_StubProvider(exc=ConnectionError("connection refused")))
    assert w3.is_connected() is False
    with pytest.raises(ProviderConnectionError, match="Problem connecting to provider"):
        w3.is_connected(show_traceback=True)


def test_is_connected_rpc_error_returns_false_and_respects_show_traceback():
    w3 = Web3(
        _StubProvider(
            {"jsonrpc": "2.0", "id": 1, "error": {"code": -32000, "message": "boom"}}
        )
    )
    assert w3.is_connected() is False
    with pytest.raises(ProviderConnectionError, match="Error received from provider"):
        w3.is_connected(show_traceback=True)


@pytest.mark.parametrize(
    "response",
    [
        {"jsonrpc": "1.0", "id": 1, "result": "conflux-rust/v3.2.0"},
        {"id": 1, "result": "conflux-rust/v3.2.0"},
    ],
)
def test_is_connected_bad_or_missing_jsonrpc_version(response):
    w3 = Web3(_StubProvider(response))
    assert w3.is_connected() is False
    with pytest.raises(ProviderConnectionError, match="Bad jsonrpc version"):
        w3.is_connected(show_traceback=True)


@pytest.mark.parametrize("response", [None, ["not-a-mapping"]])
def test_is_connected_non_mapping_response(response):
    w3 = Web3(_StubProvider(response))
    assert w3.is_connected() is False
    with pytest.raises(
        ProviderConnectionError, match="Invalid response received from provider"
    ):
        w3.is_connected(show_traceback=True)
