from web3 import Web3

DECISON_PROVENANCE_ABI = [
    {
    "inputs": [],
    "stateMutability":"nonpayable",
    "type": "constructor"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "modelHash", "type": "bytes32"},
            {"indexed": True, "name": "datasetHash","type": "bytes32"},
            {"indexed": False, "name": "accuracy", "type": "uint256"},
            {"indexed": False, "name": "f1Score", "type": "uint256"},
            {"indexed": True, "name": "registeredBy", "type": "address"},
            {"indexed": False, "name": "timestamp", "type": "uint256"}
        ],
        "name": "ModelRegistered",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "decisionID", "type": "bytes32"},
            {"indexed": True, "name": "modelHash", "type": "bytes32"},
            {"indexed": True, "name": "timestamp", "type": "uint256"}
        ],
        "name": "DecisionLinked",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs":[{"indexed": True, "name": "agent", "type": "address"}],
        "name":"AgentRevoked",
        "type": "event"
    },
    {
        "inputs":[
             {"name": "modelHash", "type": "bytes32"},
             {"name": "datasetHash", "type": "bytes32"},
             {"name": "f1Score", "type": "uint256"}
        ],
       "name": "registerModel",
       "outputs": [],
       "stateMutability": "nonpayable",
       "type": "function"
    },
    {
        "inputs": [
            {"name": "decisionID", "type": "bytes32"},
            {"name": "modelHash", "type": "bytes32"}
        ],
        "name": "linkDecision",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "modelHash", "type": "bytes32"}],
            "name": "getModelVersion",
            "outputs": [
                {"name": "datasetHash", "type": "bytes32"},
                {"name": "accuracy", "type": "uint256"},
                {"name": "f1Score", "type": "uint256"},
                {"name": "registeredBy", "type": "address"},
                {"name": "timestamp", "type": "uint256"},
                {"name": "active", "type": "bool"}
            ],
            "stateMutability": "view",
            "type": "function"
    },
    {
        "inputs": [{"name": "decisionID", "type": "bytes32"}],
        "name": "getDecisionProvenance",
        "outputs": [
            {"name": "modelHash", "type": "bytes32"},
            {"name": "datasetHash", "type": "bytes32"},
            {"name": "accuracy", "type": "uint256"},
            {"name": "f1Score", "type": "uint256"},
            {"name": "decisionTimestamp", "type": "uint256"},
            {"name": "modelTimestamp", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "decisionID", "type": "bytes32"}],
        "name": "isDecisionLinked",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name" : "getModelHistory",
        "outputs": [{"name": "", "type": "bytes32"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "agent", "type": "address"}],
        "name": "authoriseAgent",
        "outputs":[],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs":[{"name": "agent", "type": "address"}],
        "name": "isAuthorised",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "modelCount",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "decisionCount",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]

class provenanceClient:
    #client for interecting with the DecisionProvenance contract
    def __init__(
        self,
        contract_address: str,
        private_key: str,
        rpc_url: str = "http://127.0.0.1:8545"
    ):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))

        if not self.w3.is_connected():
            raise ConnectionError(
                f"ProvenanceClient: could connect to the node at {rpc_url}"
            )

        print(f"Connected to Ethereum node at {rpc_url}")
        print(f"Chain ID: {self.w3.eth.chain_id}")

        self.account = self.w3.eth.account.from_key(private_key)
        print(f"using account: {self.account.address}")

        self.contract = self.w3.eth.contract(
            address = Web3.to_checksum_address(contract_address),
            abi = DECISON_PROVENANCE_ABI
        )
        print(f"contract loaded at {contract_address}")


    def register_model (
        self,
        model_hash: str,
        dataset_hash: str,
        accuracy: float,
        f1_score: float,
    ) -> dict:
    #register a trained CNN model version on chain
    #called by train.py after training completes
        model_hash_bytes = self._hex_to_bytes(model_hash)
        dataset_hash_bytes = self._hex_to_bytes(dataset_hash)

        accuracy_scaled = int(accuracy * 10000)
        f1_scaled = int(f1_score * 10000)

        txn = self.contract.functions.registerModel(
            model_hash_bytes,
           dataset_hash_bytes,
            accuracy_scaled,
            f1_scaled
        ).build_transaction({
            "from": self.account.address,
            "nonce": self.w3.eth.get_transaction_count(self.account.address),
            "gas": 300_000,
            "gasPrice": self.w3.eth.gas_price
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

        print(f"model registered on chain: {model_hash[:20]}...")
        print(f" Accuracy : {accuracy* 100:.2f}%")
        print(f" F1 Score : {f1_score* 100:.2f}%")
        print(f" tx hash : {receipt.transactionHash.hex()}")

        return{
            "transactionHash": receipt.transactionHash,
            "blockNumber": receipt.blockNumber,
            "status": "success" if receipt.status == 1 else "failed",
            "gasUsed": receipt.gasUsed
        }

    def link_detection(
        self,
        decision_id: str,
        model_hash: str,
    ) -> dict:
        decision_id_bytes = self._hex_to_bytes32(decision_id)
        model_hash_bytes = self._hex_to_bytes32(model_hash)

        txn = self.contract.functions.linkDecision(
            decision_id_bytes,
            model_hash_bytes
        ).build_transaction({
            "from": self.account.address,
            "nonce" : self.w3.eth.get_transaction_count(self.account.address),
            "gas": 150_000,
            "gasPrice": self.w3.eth.gas_price
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = self.we.eth.wait_for_transaction_receipt(tx_hash)

        return {
            "transactionHash": receipt.transactionHash,
            "blockNumber": receipt.blockNumber,
            "status": "success" if receipt.status == 1 else "failed",
            "gasUsed": receipt.gasUsed
        }

    def get_decision_provenance (self, decision_id: str) -> dict:
        #full provenance chain for detection
        decision_id_bytes = self._hex_to_bytes32(decision_id)
        result = self.contract.functions.getDecisionProvenance(
            decision_id_bytes
        ).call()

        return{
            "model_hash": result[0].hex(),
            "dataset_hash": result[1].hex(),
            "accuracy": result[2]/10000,
            "f1_score": result[3]/10000,
            "timestamp": result[4],
            "model_timestamp": result[5]
        }

    def get_model_version(self, model_hash: str) -> dict:
        model_hash_bytes = self._hex_to_bytes32(model_hash)
        result = self.contract.functions.getModelVersion(model_hash_bytes).call()

        return{
            "dataset_hash": result[0].hex,
            "accuracy": result[1]/10000,
            "f1_score": result[2]/10000,
            "registered_by": result[3],
            "timestamp": result[4],
            "active": result[5]
        }

    def get_model_history(self) -> list:
        history = self.contract.functions.getModelHistory().call()
        return [h.hex() for h in history]

    def is_model_registered(self, model_hash: str) -> bool:
        return self.contract.functions.isModelRegistered(
            self._hex_to_bytes32(model_hash)
        ).call()

    def is_decision_linked(self, decision_id: str) -> bool:
        return self.contract.functions.isDecisionLinked(
            self._hex_to_bytes32(decision_id)
        ).call()

    def get_decision_count(self) -> int:
        return self.contract.functions.decisionCount().call()


    def get_model_count(self) -> int:
        return self.contract.functions.modelCount().call()
    

    def _hex_to_bytes32(self, hex_string: str) -> bytes:
        if hex_string is None: 
            return bytes(32)
        
        clean = hex_string.replace("0x","").replace("Ox","")

        clean = clean.strip()

        clean = clean[:64].ljust(64,"0")

        return bytes.fromhex(clean)

if __name__ == "__main__":
    CONTRACT_ADDRESS = "0x9fE46736679d2D9a65F0992F2272dE9f3c7fa6e0"
    PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"

    print("Testing ProvenanceClient connection ...")
    client = provenanceClient(
        contract_address=CONTRACT_ADDRESS,
        private_key=PRIVATE_KEY
    )

    print("\nRegistering model verision ... ")
    receipt = client.register_model(
        model_hash = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
        dataset_hash = "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
        accuracy = 0.9823,
        f1_score = 0.9750
    )
    print(f"Status: {receipt['status']}")

    print("\nLinking detection to the model...")
    receipt = client.link_detection(
        decision_id = "0xdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
        model_hash = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
    )
    print(f"Status: {receipt['status']}")

    print("\nQuerying decision provenance:")
    provenance = client.get_decison_provenance(
        "0xdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef"
    )
    for key, value in provenance.items():
        print(f" {key}: {value}")

    print(f"\nTotal models registered: {client.get_model_count()}")
    print(f"\nTotal Decisions linked: {client.get_decision_count()}")
    print(f"\nModel history: {client.get_model_history()}")
