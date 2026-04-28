#party_client
#connects detect.py to the multi-party validation contract via web3

from web3 import Web3

MULTIPARTY_VALIDATION_ABI = [
    {
        "inputs" : [
            {"name": "_validators", "type": "address[3]"}
        ],
        "stateMutability" : "nonpayable",
        "type": "constructor"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "decisionID", "type": "bytes32"},
            {"indexed": True, "name": "submittedBy", "type": "address"},
            {"indexed": False, "name": "timestamp", "type": "uint256"}
        ],
        "name": "ValidationSubmitted",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed" : True, "name":  "decisionID", "type": "bytes32"},
            {"indexed": True, "name": "validator", "type": "address"},
            {"indexed": False, "name": "approved", "type": "bool"},
            {"indexed": False, "name": "timestamp", "type": "uint256"}
        ],
        "name": "VoteCast",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "decisionID",     "type": "bytes32"},
            {"indexed": False, "name": "status",    "type": "uint256"},
            {"indexed": False, "name": "approvalCount",     "type": "uint8"},
            {"indexed": False, "name": "rejectionCount",    "type": "uint8"},
            {"indexed": False, "name": "timestamp",     "type": "uint256" }
        ],
        "name": "ValidationFinalised",
        "type": "event"
    },
    {
        "inputs": [{"name": "decisionID", "type": "bytes32"}],
        "name": "submitForValidation",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "decisionID", "type": "bytes32"},
            {"name": "approve", "type": "bool"}
        ],
        "name": "castVote",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs":[{"name": "decisionID", "type": "bytes32"}],
        "name": "getValidationRecord",
        "outputs": [
            {"name": "status", "type": "uint8"},
            {"name": "approvalCount", "type": "uint8"},
            {"name": "rejectionCount", "type": "uint8"},
            {"name": "submittedAt", "type": "uint256"},
            {"name": "finalisedAt", "type": "uint256"},
            {"name": "submittedby", "type": "address"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "decisionID", "type": "bytes32"}],
        "name": "getStatus",
        "outputs": [{"name": "", "type": "uint8"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "decisionID", "type": "bytes32"}],
        "name": "isRejected",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "decisionID", "type": "bytes32"},
            {"name": "validator", "type": "address" }
        ],
        "name" : "getValidatorVote",
        "outputs": [
            {"name": "voted", "type": "bool"},
            {"name": "vote", "type": "bool"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getValidators",
        "outputs":[{"name": "", "type": "address[3]"}],
        "stateMutability" : "view",
        "type": "function"
    },
    {
        "inputs":[],
        "name": "getCounts",
        "outputs": [
            {"name":" submissions", "type": "uint256"},
            {"name": "finalised", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name":"submissionCount",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "finalisedCount",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "", "type": "address"}],
        "name": "isValidator",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs":[],
        "name": "REQUIRED_VOTES",
        "outputs": [{"name": "", "type": "uint8"}],
        "stateMutability": "view",
        "type": "function"
    }
]


VALIDATION_STATUS = {
    0: "Pending",
    1: "Approved",
    2: "Rejected"
}

class MultiPartyClient:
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
            abi = MULTIPARTY_VALIDATION_ABI
        )
        print(f"Contract loaded at: {contract_address}")

    def submit_for_validation(self, decision_id: str) -> dict:
        decision_id_bytes = self._hex_to_bytes(decision_id)

        txn = self.contract.functions.submitForValidation(
            decision_id_bytes
        ).build_transaction({
            "from": self.account.address,
            "nonce": self.w3.eth.get_transaction_count(self.account.address),
            "gas": 150_000,
            "gasPrice": self.w3.eth.gas_price
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

        print(f"Detection submitted for validation: {decision_id[:20]}...")

        return{
            "transactionHash": receipt.transactionHash,
            "blockNumber": receipt.blockNumber,
            "status": "success" if receipt == 1 else "failed",
            "gasUsed": receipt.gasUsed
        }

    def cast_vote(self, decision_id: str, approve: bool) -> dict:
        #cast a vote on a pending detection
        decision_id_bytes = self._hex_to_bytes32(decision_id)

        txn = self.contract.functions.castVote(
            decision_id_bytes,
            approve
        ).build_transaction({
             "from": self.account.address,
            "nonce": self.w3.eth.get_transaction_count(self.account.address),
            "gas": 150_000,
            "gasPrice": self.w3.eth.gas_price
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

        vote_label = "APPROVE" if approve else "REJECT"
        print(f"Vote cast: {vote_label} on {decision_id[:20]}...")

        return{
            "transactionHash": receipt.transactionHash,
            "blockNumber": receipt.blockNumber,
            "status": "success" if receipt == 1 else "failed",
            "gasUsed": receipt.gasUsed
        }

    def get_validation_record(self, decision_id:str) -> dict:
        decision_id_bytes = self._hex_to_bytes32(decision_id)
        result = self.contract.functions.getValidationRecord(
            decision_id_bytes
        ).call()

        return {
            "status": VALIDATION_STATUS.get(result[0], "Unkown"),
            "approval_count": result[1],
            "rejection_count": result[2],
            "submitted_at": result[3],
            "finalised_at": result[4],
            "submitted_by": result[5]
        }

    def get_status(self, decision_id: str) -> str:
        decision_id_bytes = self._hex_to_bytes32(decision_id)
        status_int = self.contract.functions.getStatus(decision_id_bytes).call()
        return VALIDATION_STATUS.get(status_int, "Unknown")

    def is_pending(self, decision_id:str) -> bool:
        return self.contract.functions.isPending(
            self._hex_to_bytes32(decision_id)
        ).call()

    def is_approved(self, decision_id: str) -> bool:
        return self.contract.functions.isApproved(
            self._hex_to_bytes32(decision_id)
        ).call()

    def is_rejected(self, decision_id: str) -> bool:
        return self.contract.functions.isRejected(
            self._hex_to_bytes32(decision_id)
        ).call()

    def get_validator_vote(self, decision_id: str, validator_address: str) -> dict:
        result = self.contract.functions.getValidatorVote(
            self._hex_to_bytes32(decision_id),
            Web3.to_checksum_address(validator_address)
        ).call
        return {
            "voted": result[0],
            "vote": "Approve" if result[1] else "Reject"
        }

    def get_validators(self) -> list:
        return list(self.contract.functions.getValidators().call())

    def get_counts(self) -> dict:
        result = self.contract.functions.getCounts().call()
        return{
            "submissions": result[0],
            "finalised": result[1]
        }

    def _hex_to_bytes32(self, hex_string: str) -> bytes:
        if hex_string is None: 
            return bytes(32)
        
        clean = hex_string.replace("0x","").replace("Ox","")

        clean = clean.strip()

        clean = clean[:64].ljust(64,"0")

        return bytes.fromhex(clean)

if __name__ == "__main__":
    CONTRACT_ADDRESS = "0xCf7Ed3AccA5a467e9e704C703E8D87F634fB0Fc9"
    PRIVATE_KEY_OWNER = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
    PRIVATE_KEY_VALIDATOR1 = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
    PRIVATE_KEY_VALIDATOR2 = "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a"

    DECISION_ID = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"

    print("Testing MultiPartyClient connection...")
    client = MultiPartyClient(CONTRACT_ADDRESS, PRIVATE_KEY_OWNER)

    print(f"\nValidators: {client: get_validators()}")
    print("\nSubmitting detection for validation")
    client.submit_for_validation(DECISION_ID)
    print(f"Status: {client.get_status(DECISION_ID)}")

    print("\nValidator 1 approves...")
    v1_client = MultiPartyClient(CONTRACT_ADDRESS, PRIVATE_KEY_VALIDATOR1)
    v1_client.cast_vote(DECISION_ID, approve=True)
    print(f"Status after 1 vote: {client.get_status(DECISION_ID)}")

    print("\nValidator 2 approves...")
    v2_client = MultiPartyClient(CONTRACT_ADDRESS, PRIVATE_KEY_VALIDATOR2)
    v2_client.cast_vote(DECISION_ID, approve=True)
    print(f"Status after 2 votes: {client.get_status(DECISION_ID)}")

    print("\nFull Validation Record...")
    record = client.get_validation_record(DECISION_ID)
    for key, value in record.items():
        print(f"    {key}: {value}")

    print(f"\nCounts: {client.get_counts()}")
