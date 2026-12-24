from typing import (
    TYPE_CHECKING,
    Dict,
    Iterable,
    Optional,
    Sequence,
    Union,
    Any,
)
import warnings

from eth_keys.datatypes import (
    PrivateKey,
)

from web3.types import (
    RPCEndpoint,
)

from cfx_utils.types import (
    HexAddress,
    TxDict,
)
from cfx_account.account import (
    LocalAccount,
    Account,
)
from cfx_address import (
    Base32Address
)
from cfx_address.utils import (
    validate_network_id as validate_chain_id,
    normalize_to
)
from conflux_web3._utils.cns import (
    resolve_if_cns_name,
)
from conflux_web3._utils.rpc_abi import (
    RPC
)
from conflux_web3.middleware.base import ConfluxWeb3Middleware


if TYPE_CHECKING:
    from conflux_web3 import Web3

_PrivateKey = Union[LocalAccount, PrivateKey, str, bytes]


def _parse_chain_id(val: Any) -> int:
    if isinstance(val, int) and not isinstance(val, bool):
        return val
    if isinstance(val, str) and val.startswith(("0x", "0X")):
        return int(val, 16)
    raise ValueError(f"Invalid chainId in transaction: {val!r}")


class Wallet:
    def __init__(self, 
                account_or_accounts: Union[Iterable[_PrivateKey], _PrivateKey]=[],
                forced_chain_id: Optional[int]=None,
                ):
        """
        generate a wallet middleware object with specific chain_id and accounts to use.
        Note: this CLASS is not a web3.middleware. 
        A Wallet-type INSTANCE is the actual middleware

        Parameters
        ----------
        account_or_accounts : Union[Sequence[_PrivateKey], _PrivateKey], optional, by default []
            Any param could be private key source. 
            Both [account] and account can be served as "accounts" param.
            For LocalAccount type param, ensure chain_id and LocalAccount is consistent. 
        forced_chain_id : Optional[int], optional, by default None
            The network id of the wallet, all account will be set at the specified network, 
            and network checking will be applied to every added account. 
            If is None, then no default network id is set, and this wallet can be used in any network.
        """
        if forced_chain_id is not None:
            validate_chain_id(forced_chain_id)

        self._chain_id = forced_chain_id
        self._accounts_map: Dict[str, LocalAccount] = {}
        
        if isinstance(account_or_accounts, Iterable) and not isinstance(account_or_accounts, (str, bytes)):
            for account in account_or_accounts:
                self.add_account(account)
        else:
            self.add_account(account_or_accounts)
    
    @property
    def chain_id(self):
        return self._chain_id
    
    @property
    def forced_chain_id(self):
        return self._chain_id
    
    @forced_chain_id.setter
    def forced_chain_id(self, new_chain_id: Union[None, int]):
        """
        the forced chain id of the wallet.
        if set to not None, all account in the wallet will be converted to the corresponding network.
        After that, accounts from incompatible network cannot be added to this wallet,
        and signing transactions with a missing or mismatched chainId will raise ValueError.

        Parameters
        ----------
        new_chain_id : Union[None, int] 
            _description_
        """        
        self._chain_id = new_chain_id
        for old_address, account in self._accounts_map.copy().items():
            account.network_id = new_chain_id
            self._accounts_map.pop(old_address)
            self.add_account(account)
        self._chain_id = new_chain_id
    
    @property
    def accounts(self) -> Sequence[Union[Base32Address, HexAddress]]:
        """
        returns all accounts address in the wallet

        Returns
        -------
        Sequence[Union[Base32Address, HexAddress]]
            a sequence of Base32Address if wallet.forced_chain_id is not None
            or HexAddress if wallet.forced_chain_id is None
        """            
        return self._accounts_map.keys() # type: ignore
    
    
    def normalize_private_key_to_account(self, private_key: _PrivateKey) -> LocalAccount:
        if isinstance(private_key, LocalAccount):
            local_account = private_key
            # if self._chain_id is set, check if local_account.network_id is same as self._network_id
            if self._chain_id:
                if local_account.network_id and local_account.network_id != self._chain_id:
                    raise ValueError("wallet's chain_id and local_account's chain_id is supposed to be consistent")
            private_key = local_account.key
        # any account added to wallet is a brand new object
        return Account.from_key(private_key, self._chain_id)
    
    
    def __call__(self, w3: "Web3"):
        def request_processor(method: RPCEndpoint, params: Sequence[Any]):
            if method != RPC.cfx_sendTransaction:
                return (method, params)
            
            transaction: TxDict = params[0]
            if "from" not in transaction:
                return (method, params)
            else:
                transaction["from"] = resolve_if_cns_name(w3, transaction["from"])
                if transaction["from"] not in self:
                    return (method, params)
            
            account = self[transaction["from"]]
            if self._chain_id is not None:
                if transaction.get("chainId") is None:
                    raise ValueError(
                        f"Transaction missing chainId; wallet enforces forced_chain_id={self._chain_id}"
                    )
                tx_chain_id = _parse_chain_id(transaction["chainId"])
                if tx_chain_id != self._chain_id:
                    raise ValueError(
                        f"Transaction chainId {tx_chain_id} does not match wallet forced_chain_id {self._chain_id}"
                    )
            raw_tx = account.sign_transaction(transaction).raw_transaction
            # because param formatting has been done before middleware process
            # we do the param formatting manually
            return (RPC.cfx_sendRawTransaction, [raw_tx.to_0x_hex()])
        middleware = ConfluxWeb3Middleware(w3)
        middleware.request_processor = request_processor
        return middleware

    def _normalize_lookup_key(self, address: str) -> str:
        if self._chain_id is None:
            return normalize_to(address, None)
        try:
            decoded = Base32Address.decode(address)
        except (ValueError, TypeError) as err:
            raise KeyError(address) from err
        if decoded["network_id"] != self._chain_id:
            raise KeyError(address)
        return Base32Address(decoded["hex_address"], self._chain_id, verbose=False)

    def add_account(self, account: _PrivateKey):
        local_account = self.normalize_private_key_to_account(account)
        # assert Address.has_network_prefix
        if local_account.address in self._accounts_map:
            warnings.warn(f"Duplicate account: {local_account.address} is already in the wallet, this operation overwrites the existed old account")
        self._accounts_map[local_account.address] = local_account

    def add_accounts(self, accounts: Iterable[_PrivateKey]):
        for account in accounts:
            self.add_account(account)
    
    def __getitem__(self, address: str) -> LocalAccount:
        return self._accounts_map[self._normalize_lookup_key(address)]
    
    def __contains__(self, address: str) -> bool:
        try:
            self[address]
            return True
        except KeyError:
            return False
    
    def pop(self, address: str) -> LocalAccount:
        return self._accounts_map.pop(self._normalize_lookup_key(address))


def construct_sign_and_send_raw_middleware(
    account_or_accounts: Union[Sequence[_PrivateKey], _PrivateKey], 
    forced_chain_id: Optional[int]=None
):
    return Wallet(account_or_accounts, forced_chain_id)  # type: ignore

class SignAndSendRawMiddlewareBuilder:
    @classmethod
    def build(cls, account_or_accounts: Union[Sequence[_PrivateKey], _PrivateKey], forced_chain_id: Optional[int]=None):
        return Wallet(account_or_accounts, forced_chain_id)  # type: ignore
