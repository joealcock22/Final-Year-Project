from web3 import Web3

TRAINING_REGISTRY_ABI = [
    {
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "constructor"
    },

    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "sampleHash", "type": "Bytes32"},
            {"indexed": True, "name": "registrar", "type": "address"},
            {"indexed": False, "name":"timestamp", "type": "uint256"}
        ],
        "name": "SampleRegistered",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "registrar", "type": "address"}
        ],
        "name": "RegistrarRevoked",
        "type": "event"
    },
    {
        "inputs": [
            {"name": "sampleHash", "type": "bytes32"}
        ],
        "name": "isRegistered",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "sampleHash", "type": "bytes32"}
        ],
        "name": "getSampleDetails",
        "outputs": [
            {"name": "registered", "type": "bool"},
            {"name": "timestamp", "type": "uint256"},
            {"name": "registrar", "type": "address"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name" : "getSampleCount",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "registrar", "type": "addess"}
        ],
        "name": "authoriseRegistrar",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "registrar", "type": "address"}
        ],
        "name": "isAuthorised",
        "outputs": [{"name": "", "type":"bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "registrar", "type": "address"}
        ],
        "name": "sampleCount",
        "outputs":[{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]

class TrainingRegistryClient:
#client for interacting with the smart contract
#connecting to the preprocessing.py hash_sample()
    def __init__(
    self,
    contract_address: str,
    private_key: str,
    rpc_url: str = "http://127.0.0.1:8545"
    ):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))

        if not self.w3.is_connected():
            raise ConnectionError(
                f"TrainingRegistryClient: could not connect to node at {rpc_url}"
            )
        print(f"Connected to Ethereum node at {rpc_url}")
        print(f"Chain ID: {self.w3.eth.chain_id}")

        self.account = self.w3.eth.account.from_key(private_key)
        print(f"Using account: {self.account.address}")

        self.contract = self.w3.eth.contract(
            address = Web3.to_checksum_address(contract_address),
            abi = TRAINING_REGISTRY_ABI
        )
        print(f"Contract loaded at: {contract_address}")

    def register_sample(self, sample_hash: str) -> dict:
        #Registering a training sample on to the blockchain
        sample_hash_bytes = self._hex_to_bytes32(sample_hash)
        if self.contract.functions.isRegistered(sample_hash_bytes).call():
            print(f"Sample already registered, skipping: {sample_hash[:20]}...")
            return{
                "status": "skipped",
                "reason": "already registered",
                "sampleHash": sample_hash
            }
        txn = self.contract.functions.registerSample(
            sample_hash_bytes
        ).build_transaction({
            "from": self.account.address,
            "nonce": self.w3.eth.get_transaction_count(self.account.address),
            "gas": 150_000,
            "gasPrice": self.w3.eth.gas_price
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

        return{
            "transactionHash": receipt.transactionHash,
            "blockNumber": receipt.blockNumber,
            "status": "success" if receipt.status == 1 else "failed",
            "gasUsed": receipt.gasUsed,
            "sampleHash": sample_hash
        }

    def register_batch(self, sample_hashes: list) -> dict:
        #register multiple training sample hashes in sequence
        results = {"registered": 0, "skipped": 0, "failed": 0, "total": len(sample_hashes)}

        print(f"\nRegistering {len(sample_hashes)} samples to blockchain...")

        for i, sample_hash in enumerate(sample_hashes):
            try:
                receipt = self.register_sample(sample_hash)

                if receipt["status"] == "success":
                    results["registered"] += 1
                    print(f"[{i+1}]/{len(sample_hashes)}] Registered: {sample_hash[:20]}...")
                elif receipt["status"] == "skipped":
                    results["skipped"] += 1
            except Exception as e:
                results["failed"] += 1
                print(f"[{i+1}] / {len(sample_hashes)}] Failed: {e}")

        print(f"\nBatch Complete:")
        print(f" Registered : {results['registered']}")
        print(f" Skipped : {results['skipped']} (already on chain)")
        print(f" Failed : {results['failed']}")

        return results

    def is_registered(self, sample_hash: str) -> bool:
        #check if a sample is already registered on chain
        sample_hash_bytes = self._hex_to_bytes(sample_hash)
        return self.contract.functions.isRegistered(sample_hash_bytes).call()

    def get_sample_details(self,sample_hash: str) -> dict:
        #full details about a sample
        sample_hash_bytes = self._hex_to_bytes(sample_hash)
        result = self.contract.functions.getSampleDetails(sample_hash_bytes).call()
        return {
            "registered" : result[0],
            "timestamp": result [1],
            "registrar": result[2]
        }

    def get_sample_count(self) -> int:
        #return total number of registered samples
        return self.contract.functions.getSampleCount().call()

    def is_authorised(self, address: str) -> bool:
        #check if an address is authorised to register samples
        return self.contract.functions.isAuthorised(
            Web3.to_checksum_address(address)
        ).call()

    def _hex_to_bytes32(self, hex_string: str) -> bytes:
        if hex_string is None: 
            return bytes(32)
        
        clean = hex_string.replace("0x","").replace("Ox","")

        clean = clean.strip()

        clean = clean[:64].ljust(64,"0")

        return bytes.fromhex(clean)

if __name__ == "__main__":
    CONTRACT_ADDRESS = "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"
    PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"

    print("Testing TrainingRegistryClient connection...")
    client = TrainingRegistryClient(
        contract_address= CONTRACT_ADDRESS,
        private_key = PRIVATE_KEY
    )

    print(f"\nSample count before {client.get_sample_count()}")

    test_hashes = [
        "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80",
        "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
        "0xdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef"
    ]

    print("\nRegistering test samples...")
    results = client.register_batch(test_hashes)

    print(f"\nSample count after: {client.get_sample_count}")

    print("\nChecking sample details:")
    details = client.get_sample_details(test_hashes[0])
    for key, value in details.items():
        print(f" {key}: {value}")

    print("Testing duplicate rejection:")
    result = client.register_sample(test_hashes[0])
    print(f" Status: {result['status']}")

