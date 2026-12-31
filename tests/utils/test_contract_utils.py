import pytest
from hexbytes import HexBytes

from conflux_web3 import Web3
from conflux_web3.types import Base32Address
from cfx_address.utils import normalize_to
from conflux_web3.utils.address import get_create_address, get_create2_address

bytecode = "0x608060405234801561001057600080fd5b506101a1806100206000396000f3fe608060405234801561001057600080fd5b506004361061002b5760003560e01c80637cf5dab014610030575b600080fd5b61004a600480360381019061004591906100b1565b610060565b60405161005791906100ed565b60405180910390f35b600060018261006f9190610137565b9050919050565b600080fd5b6000819050919050565b61008e8161007b565b811461009957600080fd5b50565b6000813590506100ab81610085565b92915050565b6000602082840312156100c7576100c6610076565b5b60006100d58482850161009c565b91505092915050565b6100e78161007b565b82525050565b600060208201905061010260008301846100de565b92915050565b7f4e487b7100000000000000000000000000000000000000000000000000000000600052601160045260246000fd5b60006101428261007b565b915061014d8361007b565b925082820190508082111561016557610164610108565b5b9291505056fea26469706673582212208eb410cb79fbf08652e19d496e31d076d04be7ed242c64a44aec4c5af0f2533b64736f6c63430008130033"

INVALID_BYTECODE_HASHES = [
    pytest.param(b"", id="empty-bytes"),
    pytest.param("0x", id="empty-hex"),
    pytest.param(b"\x01", id="1-byte"),
    pytest.param(b"\x01" * 31, id="31-bytes"),
    pytest.param(b"\x01" * 33, id="33-bytes"),
    pytest.param(bytecode, id="full-bytecode"),
]

INVALID_SALTS = [
    pytest.param(b"", id="empty-bytes"),
    pytest.param(b"\x01", id="1-byte"),
    pytest.param(b"\x01" * 31, id="31-bytes"),
    pytest.param(b"\x01" * 33, id="33-bytes"),
    pytest.param(bytes.fromhex(bytecode[2:]), id="full-bytecode"),
]


def test_get_create_address():
    address = "cfx:aamz08kfa8wsu69jhhcgrwkjkh69p85wj6222847yp"
    nonce = 1
    bytecode_hash = Web3.solidity_keccak(["bytes"], [bytecode])
    expected_base32 = Base32Address("0x837f77a1e8da5b860905a07bc1921e43fbfb04ef", 1029)
    expected_hex = normalize_to("0x837f77a1e8da5b860905a07bc1921e43fbfb04ef", None)

    assert get_create_address(address, nonce, bytecode_hash) == expected_base32
    assert get_create_address(Base32Address(address).hex_address, nonce, bytecode_hash) == expected_hex
    assert get_create_address(address, nonce, bytes(bytecode_hash)) == expected_base32
    assert get_create_address(address, nonce, f"0x{bytecode_hash.hex()}") == expected_base32


def test_get_create2_address():
    salt = (1111).to_bytes(32, "big")
    bytecode_hash = Web3.solidity_keccak(["bytes"], [bytecode])
    create2_factory_address = "0x8A3A92281Df6497105513B18543fd3B60c778E40"
    expected_hex = normalize_to("0x80ac53cc16c0b58dc5bde5af47f5ef9e84693fe4", None)
    expected_base32 = normalize_to("0x80ac53cc16c0b58dc5bde5af47f5ef9e84693fe4", 1029)

    assert get_create2_address(create2_factory_address, salt, bytecode_hash) == expected_hex
    assert get_create2_address(Base32Address(create2_factory_address, 1029), salt, bytecode_hash) == expected_base32
    assert get_create2_address(create2_factory_address, bytearray(salt), bytes(bytecode_hash)) == expected_hex
    assert get_create2_address(create2_factory_address, HexBytes(salt), f"0x{bytecode_hash.hex()}") == expected_hex


@pytest.mark.parametrize("invalid_bytecode_hash", INVALID_BYTECODE_HASHES)
def test_get_create_address_rejects_invalid_bytecode_hash_length(invalid_bytecode_hash):
    address = "cfx:aamz08kfa8wsu69jhhcgrwkjkh69p85wj6222847yp"
    with pytest.raises(ValueError, match="bytecode_hash must be 32 bytes"):
        get_create_address(address, 1, invalid_bytecode_hash)


@pytest.mark.parametrize("invalid_bytecode_hash", INVALID_BYTECODE_HASHES)
def test_get_create2_address_rejects_invalid_bytecode_hash_length(invalid_bytecode_hash):
    salt = (1111).to_bytes(32, "big")
    create2_factory_address = "0x8A3A92281Df6497105513B18543fd3B60c778E40"
    with pytest.raises(ValueError, match="bytecode_hash must be 32 bytes"):
        get_create2_address(create2_factory_address, salt, invalid_bytecode_hash)


@pytest.mark.parametrize("invalid_salt", INVALID_SALTS)
def test_get_create2_address_rejects_invalid_salt_length(invalid_salt):
    bytecode_hash = Web3.solidity_keccak(["bytes"], [bytecode])
    create2_factory_address = "0x8A3A92281Df6497105513B18543fd3B60c778E40"
    with pytest.raises(ValueError, match="salt must be 32 bytes"):
        get_create2_address(create2_factory_address, invalid_salt, bytecode_hash)


@pytest.mark.parametrize("invalid_salt", [
    pytest.param("0x" + "00" * 32, id="hex-str"),
    pytest.param(1111, id="int"),
    pytest.param(None, id="none"),
])
def test_get_create2_address_rejects_invalid_salt_type(invalid_salt):
    bytecode_hash = Web3.solidity_keccak(["bytes"], [bytecode])
    create2_factory_address = "0x8A3A92281Df6497105513B18543fd3B60c778E40"
    with pytest.raises(TypeError, match="salt must be bytes or bytearray"):
        get_create2_address(create2_factory_address, invalid_salt, bytecode_hash)
