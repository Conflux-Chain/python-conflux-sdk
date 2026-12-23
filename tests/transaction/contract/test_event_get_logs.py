from typing import Any, List

import pytest
from eth_utils import keccak
from web3.exceptions import Web3TypeError
from web3.providers.base import BaseProvider
from web3.types import RPCResponse

from cfx_address import Base32Address
from conflux_web3 import Web3

VICTIM_ADDR = Base32Address("0x8" + "1" * 39, 1029, verbose=True)
SECOND_ADDR = Base32Address("0x8" + "3" * 39, 1029, verbose=True)
DEPOSITOR_ADDR = Base32Address("0x1" + "4" * 39, 1029, verbose=True)

DEPOSITED_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "from", "type": "address"},
            {"indexed": True, "name": "to", "type": "address"},
            {"indexed": False, "name": "value", "type": "uint256"},
        ],
        "name": "Deposited",
        "type": "event",
    }
]


def _make_deposited_log(emitter: str, value: int) -> dict:
    topic0 = "0x" + keccak(text="Deposited(address,address,uint256)").hex()
    word = "0x" + "0" * 24 + DEPOSITOR_ADDR.hex_address[2:]
    return {
        "address": emitter,
        "topics": [topic0, word, word],
        "data": "0x" + value.to_bytes(32, "big").hex(),
        "blockHash": "0x" + "ab" * 32,
        "epochNumber": "0x64",
        "transactionHash": "0x" + "cd" * 32,
        "transactionIndex": "0x0",
        "logIndex": "0x0",
        "transactionLogIndex": "0x0",
    }


class _RecordingLogsProvider(BaseProvider):
    def __init__(self, returned_logs: List[dict]) -> None:
        super().__init__()
        self.returned_logs = returned_logs
        self.sent_filters: List[Any] = []

    def make_request(self, method, params):
        if method == "cfx_clientVersion":
            return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": "conflux-mock"})
        if method == "cfx_getStatus":
            return RPCResponse(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {
                        "bestHash": "0x" + "00" * 32,
                        "chainId": hex(1029),
                        "networkId": hex(1029),
                        "blockNumber": "0x1",
                        "epochNumber": "0x10",
                        "latestCheckpoint": "0x1",
                        "latestConfirmed": "0x10",
                        "latestState": "0x10",
                        "latestFinalized": "0x1",
                        "ethereumSpaceChainId": hex(1030),
                        "pendingTxNumber": "0x0",
                    },
                }
            )
        if method == "cfx_getLogs":
            self.sent_filters.append(params[0])
            return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": self.returned_logs})
        return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": None})

    def is_connected(self, show_traceback=False):
        return True


def test_bound_event_get_logs_defaults_address_filter_to_contract_address():
    victim_lower = str(Base32Address(VICTIM_ADDR, verbose=False))
    provider = _RecordingLogsProvider([_make_deposited_log(victim_lower, 42)])
    w3 = Web3(provider, cns=None)
    contract = w3.cfx.contract(address=VICTIM_ADDR, abi=DEPOSITED_ABI)

    # Both bound event class and bound event instance must send contract.address
    for event_handle in (contract.events.Deposited, contract.events.Deposited()):
        logs = event_handle.get_logs(from_epoch="latest_state")
        assert provider.sent_filters[-1]["address"] == VICTIM_ADDR
        assert len(logs) == 1
        assert logs[0]["address"] == VICTIM_ADDR
        assert logs[0]["args"]["value"] == 42


def test_event_get_logs_supports_explicit_single_and_multiple_addresses():
    second_lower = str(Base32Address(SECOND_ADDR, verbose=False))
    provider = _RecordingLogsProvider([_make_deposited_log(second_lower, 20)])
    w3 = Web3(provider, cns=None)
    unbound = w3.cfx.contract(abi=DEPOSITED_ABI)

    single_logs = unbound.events.Deposited.get_logs(
        from_epoch="latest_state",
        address=str(SECOND_ADDR),
    )
    assert provider.sent_filters[-1]["address"] == SECOND_ADDR
    assert [log["args"]["value"] for log in single_logs] == [20]

    multi_logs = unbound.events.Deposited.get_logs(
        from_epoch="latest_state",
        address=[VICTIM_ADDR, second_lower],
    )
    assert provider.sent_filters[-1]["address"] == [VICTIM_ADDR, Base32Address(second_lower)]
    assert [log["args"]["value"] for log in multi_logs] == [20]


def test_unbound_event_get_logs_requires_address_and_rejects_empty_sequence():
    provider = _RecordingLogsProvider([])
    w3 = Web3(provider, cns=None)
    unbound = w3.cfx.contract(abi=DEPOSITED_ABI)

    with pytest.raises(Web3TypeError):
        unbound.events.Deposited.get_logs(from_epoch="latest_state")

    with pytest.raises(ValueError):
        unbound.events.Deposited.get_logs(from_epoch="latest_state", address=[])

    assert provider.sent_filters == []
