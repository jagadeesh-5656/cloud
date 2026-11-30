import json
import os
from pathlib import Path

from dotenv import load_dotenv
from web3 import Web3

# Project root
PROJECT_DIR = Path(__file__).resolve().parents[2]

# Load environment variables
load_dotenv(PROJECT_DIR / ".env")

BLOCKCHAIN_URL = os.getenv("BLOCKCHAIN_URL")
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")

if not all([BLOCKCHAIN_URL, PRIVATE_KEY, CONTRACT_ADDRESS]):
    raise RuntimeError("Blockchain configuration missing from .env")

# Connect to blockchain
web3 = Web3(Web3.HTTPProvider(BLOCKCHAIN_URL))

if not web3.is_connected():
    raise RuntimeError("Cannot connect to blockchain node")

account = web3.eth.account.from_key(PRIVATE_KEY)

# Load contract ABI
ABI_PATH = (
    PROJECT_DIR
    / "blockchain"
    / "artifacts"
    / "contracts"
    / "Lock.sol"
    / "FileIntegrity.json"
)

with open(ABI_PATH, "r") as f:
    contract_data = json.load(f)

contract_abi = contract_data["abi"]

# Load deployed contract
contract = web3.eth.contract(
    address=Web3.to_checksum_address(CONTRACT_ADDRESS),
    abi=contract_abi,
)


def store_hash(file_id, file_hash):
    nonce = web3.eth.get_transaction_count(account.address, "pending")

    transaction = contract.functions.storeHash(
        int(file_id), str(file_hash)
    ).build_transaction({
        "from": account.address,
        "nonce": nonce,
        "gas": 200000,
        "gasPrice": web3.eth.gas_price,
        "chainId": web3.eth.chain_id,
    })

    signed_transaction = account.sign_transaction(transaction)

    tx_hash = web3.eth.send_raw_transaction(
        signed_transaction.raw_transaction
    )

    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

    if receipt.status != 1:
        raise RuntimeError("Blockchain transaction failed")

    return tx_hash.hex()


def get_hash(file_id):
    return contract.functions.getHash(int(file_id)).call()


def verify_hash(file_id, file_hash):
    return contract.functions.verifyHash(
        int(file_id), str(file_hash)
    ).call()
