# Change Logs

## 1.5.0

* chore: bump web3.py to 7.15.0, require Python >=3.10, and support Python 3.10–3.14 (#76)
* chore: bump cfx-address and cfx-account requirements to >=1.3.0,<2 (#85)
* fix(wallet): enforce forced_chain_id on signing, accept single private key, and normalize address lookups (#78)
* fix(contract): default event get_logs address filter to contract address (#77)
* fix(contract): handle unknown or omitted chain_id in get_contract_metadata (#84)
* fix(providers): pass method_disallowlist to HTTPProvider retry check (#80)
* fix: align Web3.is_connected with upstream show_traceback and remove bare asserts (#82)

## 1.4.4

* chore: pin typing-extensions to 4.13.2

## 1.4.3

* chore: bump web3.py to 7.11.1

## 1.4.2

* chore: bump web3.py to 7.10.0
* chore: pin cfx-* package versions

## 1.4.1

* fix: packing issues

## 1.4.0

* bump web3.py to 7.8.0
  * middleware refactor with web3.py v6 -> v7 change
* feat: provider supports default retry
* feat: embedded contract name with type hints
* feat: supports EIP-1559
* chore: improved ci and docs
* incompatible changes: fromEpoch/toEpoch -> from_epoch/to_epoch

## 1.3.0

* bump web3.py to 6.20.x
* deprecate python3.7 and support python3.13
* signing middleware defaults to dynamic fee

## 1.2.5

* feat: add `get_create_address`, `get_create2_address` in `web3.utils.address`

## 1.2.4

* fix: `estimate_gas_and_collateral` with drip uint gas price

## 1.2.3

* fix: dependency issues

## 1.2.2

* update relying deps version

## 1.2.1

* fix: missed interface(`getAvailableStoragePoints`) for internal contract `SponsorWhitelistControl`
* RPC support:
  * `storagePointProp` field for `cfx_getParamsFromVote` return value
* support python 3.12

## 1.2.0

* bump web3.py to 6.8.0
  * remove cfxpm module
* RPC support
  * filter rpcs
  * cfx_getEpochReceipts
  * CIP-107 RPC updates
  * missed get_admin interface

## 1.1.0

* bump web3.py to 6.2.0

## 1.0.2

* name service configuration

## 1.0.1

* Add API documents
* Support python 3.11

## 1.0.0

* Release

## 1.0.0-dev8

* fix: error caused by `find_functions_by_identifier`
* add more strict format checking for `is_cns_name`

## 1.0.0-dev7

* type hints: migrate to `Pylance`; add `py.typed`
* fix: cns recursive import problem
* feature: default network id by using `web3.address`
* feature: support python3.7
* doc: add inline documents for frequently used RPCs
* change: recover `estimate_gas_and_collateral`, `gas_price` returned token units

## 1.0.0-dev6

* bug fix: include the contract metadata in the release

## 1.0.0-dev4

* Response containing "address" from rpc is wrapped by `Base32Address`
  * including contract return values
* Introduces token unit `CFX`, `GDrip` and `Drip`
  * responses are formatted using Drip/GDrip/CFX
  * Drip/GDrip/CFX can be used as gas price or value
* CNS support
  * available by using `w3.cns` or `w3.ens`
  * supports name service resolve as web3.py (as receiver/sender/parameter)
  * (unstable) supports `w3.cns.setup_address` and `w3.cns.setup_owner`

## 1.0.0-dev3

* bump web3.py version
  * web3.py: 6.0.0b4->6.0.0b5
  * eth-account(required by cfx-account): ~=7.0.0

## 1.0.0-dev2

* Optimizes web3.py hacking mechanisms
  * hacking codes are moved to `conflux_web3._hook.py`
* Basic support for ethpm (furthur supports are not in plan)
* The default account will be added to wallet if `w3.cfx.default_account` setter receives a `LocalAccount` object
  * `w3.cfx.default_account` is still a `Base32Address`
* `.finalized()` apis are tests.
* Fix contract constructor's `build_transaction()` bugs
* Add `name` parameter to `w3.cfx.contract()`
  * supports internal contracts including `AdminControl`, `SponsorWhitelistControl`, `Staking`, `PoSRegister`, `CrossSpaceCall`, `ParamsControl`
  * supports specific contracts added in genesis block, including `Create2Factory`, `ERC1820`
  * supports `Faucet` in testnet
  * supports `cUSDT` and `FC` in mainnet and testnet
