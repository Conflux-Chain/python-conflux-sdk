from uuid import uuid4
import sys
import pytest
from conflux_web3 import Web3
from cns import CNS
from cfx_account import LocalAccount
from conflux_web3.exceptions import (
    NameServiceNotSet
)

@pytest.fixture
def to_test_cns_write_api(use_testnet: bool) -> bool:
    # currently we only support cns write api on testnet
    # so we only do tests on python3.8 to avoid nonce problems
    # return sys.version_info.minor == 8 and use_testnet
    return False

def test_cns(w3: Web3, use_testnet: bool, ens_name: str, ens_account: LocalAccount):
    if use_testnet and ens_name:
        ns = CNS.fromWeb3(w3)
        assert ns.address(ens_name)
        if ens_account:
            assert ns.address(ens_name) == ens_account.address

def test_cns_from_address(use_testnet: bool, ens_name: str, ens_account: LocalAccount):
    if use_testnet:
        provider = Web3.HTTPProvider("https://test.confluxrpc.com")
        cns = CNS(provider, "cfxtest:acemru7fu1u8brtyn3hrtae17kbcd4pd9u2m761bta")
        assert cns.address(ens_name) == ens_account.address
        w3 = Web3(provider, cns=cns)
        assert w3.cns.address(ens_name) == ens_account.address



def test_cns_with_rpc(w3: Web3, use_testnet: bool, ens_name: str):
    if use_testnet:
        balance = w3.cfx.get_balance(ens_name)
        assert balance >= 0
    else:
        with pytest.raises(NameServiceNotSet):
            balance = w3.cfx.get_balance("hello45678oiuytrrtyuiytredcv.web3")

     
def test_cns_usage_as_contract_param(w3: Web3, to_test_cns_write_api: bool, account: LocalAccount, ens_name: str):
    if to_test_cns_write_api:
        w3.cfx.default_account = account
        erc20 = w3.cfx.contract(name="ERC20", with_deployment_info=False)
        addr = erc20.constructor("Token", "T", 100).transact().executed()["contractCreated"]
        assert addr is not None
        erc20 = erc20(address=addr)
        assert erc20.functions.transfer(ens_name, 100).transact().executed()
        assert erc20.caller.balanceOf(ens_name) == 100 


def test_cns_as_sender(w3: Web3, to_test_cns_write_api: bool, ens_account: LocalAccount, ens_name: bool):
    if to_test_cns_write_api:
        w3.wallet.add_account(ens_account)
        w3.cfx.send_transaction({
            "to": w3.account.create().address,
            "value": 100,
            "from": ens_name
        }).executed()


def test_cns_as_contract_address(w3: Web3, to_test_cns_write_api: bool):
    if to_test_cns_write_api:
        faucet = w3.cfx.contract("faucet.web3", name="Faucet", with_deployment_info=False)
        assert faucet.address == "cfxtest:acejjfa80vj06j2jgtz9pngkv423fhkuxj786kjr61"
        account = w3.cfx.account.create()
        w3.cfx.default_account = account
        faucet.functions.claimCfx().transact().executed()

def test_cns_as_default_account(w3: Web3, use_testnet: bool, ens_name: str, ens_account: LocalAccount):
    if use_testnet:
        w3.cfx.default_account = ens_name
        assert w3.cfx.default_account == ens_account.address

def test_cns_owner(w3: Web3, use_testnet: bool, ens_name: str):
    if use_testnet:
        assert w3.ens.owner(ens_name)

# def test_setup_owner(w3: Web3, account):
#     w3.cns.allow_unstable_api = True
#     w3.cfx.default_account = account
#     w3.cns.setup_owner("test.web3", wrapped=True)


def test_setup_address(w3: Web3, to_test_cns_write_api: bool, ens_account: LocalAccount):
    if to_test_cns_write_api:
        w3.cns.allow_unstable_api = True
        w3.cfx.default_account = ens_account
        random_address = w3.account.create().address
        
        assert w3.cns.setup_address("test.web3", random_address, wrapped=True).executed()

        # test setup subdomain address
        random_subdomain = uuid4()
        assert w3.cns.setup_address(f"{random_subdomain}.test.web3", random_address, wrapped=True).executed()
        assert w3.cns.address(f"{random_subdomain}.test.web3") == random_address
        

def test_cns_wallet(w3: Web3, use_testnet: bool):
    if use_testnet:
        assert w3.wallet is w3.cns.w3.wallet


def test_cns_default_account(w3: Web3, use_testnet: bool, account: LocalAccount):
    if use_testnet:
        w3.cfx.default_account = account
        assert w3.cfx.default_account == w3.ens.w3.cfx.default_account


def test_cns_ensip10_unset_returns_none_and_set_returns_base32():
    import time
    from eth_abi import encode as abi_encode
    from eth_utils import keccak
    from web3.exceptions import NameNotFound
    from web3.providers.base import BaseProvider
    from web3.types import RPCResponse
    from cfx_address import Base32Address
    from conflux_web3._utils.cns import resolve_if_cns_name

    registry_addr = Base32Address("0x8" + "a" * 39, 1029)
    resolver_addr = Base32Address("0x8" + "b" * 39, 1029)
    token_addr = Base32Address("0x8" + "c" * 39, 1029)
    alice_hex = "0x1" + "9" * 39
    alice_base32 = Base32Address(alice_hex, 1029, verbose=True)

    sel_resolver = keccak(text="resolver(bytes32)")[:4]
    sel_supports = keccak(text="supportsInterface(bytes4)")[:4]
    sel_resolve = keccak(text="resolve(bytes,bytes)")[:4]

    cfx_node = keccak(b"\x00" * 32 + keccak(text="cfx"))
    unset_node = keccak(cfx_node + keccak(text="unset"))
    alice_node = keccak(cfx_node + keccak(text="alice"))

    class _MockEnsip10Provider(BaseProvider):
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
            if method == "cfx_getBlockByEpochNumber":
                return RPCResponse(
                    {"jsonrpc": "2.0", "id": 1, "result": {"timestamp": hex(int(time.time()))}}
                )
            if method == "cfx_call":
                data = bytes.fromhex(params[0]["data"][2:])
                sel = data[:4]
                if sel == sel_resolver:
                    encoded = abi_encode(["address"], [resolver_addr.hex_address])
                elif sel == sel_supports:
                    encoded = abi_encode(["bool"], [data[4:8] == bytes.fromhex("9061b923")])
                elif sel == sel_resolve:
                    target = alice_hex if alice_node in data else "0x" + "00" * 20
                    assert unset_node in data or alice_node in data
                    encoded = abi_encode(["bytes"], [abi_encode(["address"], [target])])
                else:
                    encoded = b""
                return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": "0x" + encoded.hex()})
            return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": None})

        def is_connected(self, show_traceback=False):
            return True

    provider = _MockEnsip10Provider()
    w3 = Web3(provider, cns=CNS(provider, addr=registry_addr))

    assert w3.cns.address("unset.cfx") is None
    with pytest.raises(NameNotFound):
        resolve_if_cns_name(w3, "unset.cfx")

    resolved_alice = w3.cns.address("alice.cfx")
    assert isinstance(resolved_alice, Base32Address)
    assert resolved_alice == alice_base32
    assert resolve_if_cns_name(w3, "alice.cfx") == alice_base32

    erc20_abi = [
        {
            "name": "transfer",
            "type": "function",
            "stateMutability": "nonpayable",
            "inputs": [
                {"name": "to", "type": "address"},
                {"name": "amount", "type": "uint256"},
            ],
            "outputs": [{"name": "", "type": "bool"}],
        }
    ]
    token = w3.cfx.contract(address=token_addr, abi=erc20_abi)
    with pytest.raises(NameNotFound):
        token.functions.transfer("unset.cfx", 1000).build_transaction(
            {
                "from": Base32Address("0x1" + "1" * 39, 1029),
                "nonce": 0,
                "gas": 100000,
                "gasPrice": 1,
                "storageLimit": 0,
                "epochHeight": 1,
                "chainId": 1029,
            }
        )

    # Defense-in-depth: even if a custom CNS object returns a zero address, resolve_if_cns_name rejects it
    class _ZeroCNS:
        def __init__(self, returned):
            self._returned = returned

        def address(self, _name):
            return self._returned

    for zero_val in ("0x" + "00" * 20, Base32Address.zero_address(1029)):
        w3_custom = Web3(provider, cns=_ZeroCNS(zero_val))
        with pytest.raises(NameNotFound):
            resolve_if_cns_name(w3_custom, "zero.cfx")

