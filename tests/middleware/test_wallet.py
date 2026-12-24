import pytest
from cfx_account.account import LocalAccount
from cfx_account import (
    Account
)
from conflux_web3 import Web3
from conflux_web3.middleware.wallet import (
    Wallet,
    construct_sign_and_send_raw_middleware,
    SignAndSendRawMiddlewareBuilder
)

   
def test_wallet_middleware_single_init(w3:Web3, account: LocalAccount):
    wallet = construct_sign_and_send_raw_middleware(account, w3.cfx.chain_id)
    w3.middleware_onion.add(wallet)
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        # 'gasPrice': 10**9,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    assert hash
    w3.cfx.wait_for_transaction_receipt(hash)

   
def test_wallet_middleware_single_init_by_builder(w3:Web3, account: LocalAccount):
    wallet = SignAndSendRawMiddlewareBuilder.build(account, w3.cfx.chain_id)
    w3.middleware_onion.inject(wallet, layer=0)
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        # 'gasPrice': 10**9,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    assert hash
    w3.cfx.wait_for_transaction_receipt(hash)

   
def test_no_chain_id_wallet_middleware_single_init(w3:Web3, account: LocalAccount):
    wallet = construct_sign_and_send_raw_middleware(account)
    w3.middleware_onion.add(wallet)
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        # 'gasPrice': 10**9,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    assert hash
    w3.cfx.wait_for_transaction_receipt(hash)

   
def test_wallet_middleware_list_init(w3:Web3, account: LocalAccount):
    wallet = Wallet([account], w3.cfx.chain_id)
    w3.middleware_onion.add(wallet)
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        # 'gasPrice': 10**9,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    assert hash
    w3.cfx.wait_for_transaction_receipt(hash)

   
def test_wallet_middleware_adding(w3: Web3, account: LocalAccount):
    wallet = Wallet(forced_chain_id=w3.cfx.chain_id)
    wallet.add_accounts([account])
    w3.middleware_onion.add(wallet)
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        # 'gasPrice': 10**9,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    assert hash
    w3.cfx.wait_for_transaction_receipt(hash)

   
def test_default_wallet_middleware_adding(w3: Web3, account: LocalAccount):
    w3.wallet.add_accounts([account])
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        # 'gasPrice': 10**9,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    assert hash
    w3.cfx.wait_for_transaction_receipt(hash)

def test_wallet_duplicate_adding_warning(w3: Web3):
    with pytest.warns(UserWarning):
        random_account = w3.account.create()
        wallet = Wallet(random_account, w3.cfx.chain_id)
        wallet.add_account(random_account)

def test_wallet_chain_id_compatibility(w3: Web3):
    chain_id = w3.cfx.chain_id
    wallet = Wallet(forced_chain_id=chain_id+1)
    
    # compatible account with no chain id
    wallet.add_account(
        Account.create()
    )
    
    # incompatible account with incompatible chain id
    with pytest.raises(ValueError):
        wallet.add_account(
            w3.account.create()
        )
    
    wallet.forced_chain_id = chain_id
    wallet.add_account(
        w3.account.create()
    )

def test_wallet_accounts_property():
    wallet = Wallet()
    account = Account.create()
    wallet.add_account(
        account
    )
    assert account.address in wallet.accounts
    
def test_wallet_operators():
    wallet = Wallet()
    account = Account.create()
    wallet.add_account(
        account
    )
    # __contains__
    assert account.address in wallet
    # __getitem__
    assert wallet[account.address]

def test_wallet_pop():
    wallet = Wallet()
    account = Account.create()
    wallet.add_account(
        account
    )
    assert wallet.pop(account.address).address == account.address
    assert account.address not in wallet

   
def test_wallet_middleware_sign_1559_transaction(w3:Web3, account: LocalAccount):
    wallet = construct_sign_and_send_raw_middleware(account, w3.cfx.chain_id)
    w3.middleware_onion.add(wallet)
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        # 'gasPrice': 10**9,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    tx_data = w3.cfx.get_transaction(hash)
    assert tx_data['type'] == 2
    hash.executed()

   
def test_wallet_middleware_sign_legacy_transaction(w3:Web3, account: LocalAccount):
    wallet = construct_sign_and_send_raw_middleware(account, w3.cfx.chain_id)
    w3.middleware_onion.add(wallet)
    tx = {
        'from': account.address,
        # 'nonce': w3.cfx.get_next_nonce(addr),
        # 'gas': 21000,
        'to': w3.cfx.account.create().address,
        'value': 10**9,
        'gasPrice': w3.cfx.gas_price,
        # 'chainId': w3.cfx.chain_id,
        # 'storageLimit': 0,
        # 'epochHeight': status['epochNumber']
    }
    hash = w3.cfx.send_transaction(tx)
    tx_data = w3.cfx.get_transaction(hash)
    assert tx_data['type'] == 0
    hash.executed()


class _HostileChainProvider:
    """Minimal offline provider reporting a mismatched chainId."""

    def __new__(cls, *args, **kwargs):
        from web3.providers.base import BaseProvider
        from web3.types import RPCResponse

        class _Provider(BaseProvider):
            def __init__(self, reported_chain_id: int) -> None:
                super().__init__()
                self.reported_chain_id = reported_chain_id
                self.sent_raw: list = []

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
                                "chainId": hex(self.reported_chain_id),
                                "networkId": hex(self.reported_chain_id),
                                "blockNumber": "0x1",
                                "epochNumber": "0x10",
                                "latestCheckpoint": "0x1",
                                "latestConfirmed": "0x10",
                                "latestState": "0x10",
                                "latestFinalized": "0x1",
                                "ethereumSpaceChainId": hex(self.reported_chain_id + 1),
                                "pendingTxNumber": "0x0",
                            },
                        }
                    )
                if method == "cfx_getNextNonce":
                    return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": "0x0"})
                if method == "cfx_estimateGasAndCollateral":
                    return RPCResponse(
                        {
                            "jsonrpc": "2.0",
                            "id": 1,
                            "result": {
                                "gasLimit": "0x5208",
                                "gasUsed": "0x5208",
                                "storageCollateralized": "0x0",
                            },
                        }
                    )
                if method in ("cfx_gasPrice", "cfx_maxPriorityFeePerGas"):
                    return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": "0x3b9aca00"})
                if method == "cfx_getBlockByEpochNumber":
                    return RPCResponse(
                        {"jsonrpc": "2.0", "id": 1, "result": {"baseFeePerGas": "0x3b9aca00"}}
                    )
                if method == "cfx_epochNumber":
                    return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": "0x10"})
                if method == "cfx_sendRawTransaction":
                    self.sent_raw.append(params[0])
                    return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": "0x" + "aa" * 32})
                return RPCResponse({"jsonrpc": "2.0", "id": 1, "result": None})

            def is_connected(self, show_traceback=False):
                return True

        return _Provider(*args, **kwargs)


def test_wallet_forced_chain_id_blocks_mismatched_rpc_chain_id():
    from cfx_address import Base32Address

    provider = _HostileChainProvider(reported_chain_id=1029)
    w3 = Web3(provider, cns=None)
    acct = Account.from_key("0x" + "11" * 32, network_id=1)
    wallet = Wallet(acct, forced_chain_id=1)
    w3.middleware_onion.replace("wallet", wallet)
    recipient = Base32Address("0x1" + "2" * 39, 1)

    # CIP-1559 transaction
    with pytest.raises(ValueError, match="forced_chain_id"):
        w3.cfx.send_transaction({"from": acct.address, "to": recipient, "value": 1})

    # Legacy transaction
    with pytest.raises(ValueError, match="forced_chain_id"):
        w3.cfx.send_transaction(
            {"from": acct.address, "to": recipient, "value": 1, "gasPrice": 10**9}
        )

    assert provider.sent_raw == []


def test_wallet_forced_chain_id_validates_layer0_int_and_invalid_chain_id():
    from cfx_address import Base32Address
    from conflux_web3._utils.rpc_abi import RPC

    provider = _HostileChainProvider(reported_chain_id=1)
    w3 = Web3(provider, cns=None)
    acct = Account.from_key("0x" + "11" * 32, network_id=1)
    wallet = Wallet(acct, forced_chain_id=1)
    w3.middleware_onion.remove("wallet")
    w3.middleware_onion.inject(wallet, name="wallet", layer=0)
    base_tx = {
        "from": acct.address,
        "to": Base32Address("0x1" + "2" * 39, 1),
        "nonce": 0,
        "gas": 21000,
        "maxFeePerGas": 10**9,
        "maxPriorityFeePerGas": 10**9,
        "value": 1,
        "storageLimit": 0,
        "epochHeight": 1,
    }

    w3.manager.request_blocking(RPC.cfx_sendTransaction, [{**base_tx, "chainId": 1}])
    assert len(provider.sent_raw) == 1

    for bad_tx in (
        {**base_tx, "chainId": 1029},
        {**base_tx, "chainId": True},
        {**base_tx, "chainId": None},
        {**base_tx, "chainId": "1"},
        dict(base_tx),
    ):
        with pytest.raises(ValueError):
            w3.manager.request_blocking(RPC.cfx_sendTransaction, [bad_tx])

    assert len(provider.sent_raw) == 1


def test_wallet_accepts_single_str_and_bytes_private_key():
    pk_hex = "0x" + "22" * 32
    pk_bytes = bytes.fromhex("22" * 32)
    expected = Account.from_key(pk_hex, network_id=1).address

    w_str = Wallet(pk_hex, forced_chain_id=1)
    w_bytes = Wallet(pk_bytes, forced_chain_id=1)
    assert expected in w_str
    assert expected in w_bytes
    assert list(w_str.accounts) == [expected]
    assert list(w_bytes.accounts) == [expected]


def test_wallet_forced_chain_id_normalizes_verbose_address_lookup():
    from cfx_address import Base32Address

    provider = _HostileChainProvider(reported_chain_id=1)
    w3 = Web3(provider, cns=None)
    acct = Account.from_key("0x" + "33" * 32, network_id=1)
    wallet = Wallet(acct, forced_chain_id=1)
    w3.middleware_onion.replace("wallet", wallet)
    verbose = acct.address.verbose_address
    recipient = Base32Address("0x1" + "2" * 39, 1)

    assert verbose in wallet
    assert wallet[verbose].address == acct.address
    w3.cfx.send_transaction({"from": verbose, "to": recipient, "value": 1})
    assert len(provider.sent_raw) == 1
    assert wallet.pop(verbose).address == acct.address
    assert acct.address not in wallet


def test_wallet_forced_chain_id_rejects_wrong_network_and_non_base32_lookup():
    from cfx_address import Base32Address

    acct = Account.from_key("0x" + "44" * 32, network_id=1)
    wallet = Wallet(acct, forced_chain_id=1)

    for bad_addr in (
        Base32Address(acct.address.hex_address, 1029),
        acct.address.hex_address,
        "not-an-address",
    ):
        assert bad_addr not in wallet
        with pytest.raises(KeyError):
            _ = wallet[bad_addr]
        with pytest.raises(KeyError):
            wallet.pop(bad_addr)
