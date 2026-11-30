from backend.services.blockchain_service import (
    store_hash,
    get_hash,
    verify_hash
)

file_id = 10000

original_hash = "1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"

modified_hash = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

print("Storing hash on blockchain...")

receipt = store_hash(file_id, original_hash)

print("Transaction successful!")
print("Block number:", receipt.blockNumber)

print("\nRetrieving hash...")
retrieved_hash = get_hash(file_id)

print("Retrieved hash:", retrieved_hash)

print("\nVerifying original hash...")
print("Result:", verify_hash(file_id, original_hash))

print("\nVerifying modified hash...")
print("Result:", verify_hash(file_id, modified_hash))
