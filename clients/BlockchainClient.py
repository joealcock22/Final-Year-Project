#Connects detect.py to the blockchain smart contracts via web3
from typing import Self
from web3 import Web3
import hashlib
import json
import os

ALERT_VERIFICATION_ABI = [
    {
    "inputs": [],
    "stateMutability" : "nonpayable",
    "type" : "constructor"
    },
    {
        "anonymous" : False,
        "inputs": [
            {"indexed": True, "name": "decisionID", "type": "bytes32"},
            {"indexed": True, "name": "inputHash", "type": "bytes32"},
            {"indexed": False, "name": "modelHash", "type": "bytes32"},
            {"indexed": False, "name": "isAttack", "type": "bool"},
            {"indexed": False, "name": "confidence", "type": "uint8"},
            {"indexed": False, "name": "timestamp", "type": "uint256"}
        ],
        "name" : "AlertLogged",
        "type": "event"
    },
    {
        "inputs": [
            {"name": "decisionID", "type": "bytes32"},
            {"name": "inputHash", "type": "bytes32"},
            {"name": "modelHash", "type": "bytes32"},
            {"name": "isAttack", "type": "bool"},
            {"name": "confidence", "type": "uint8"}
        ],
        "name": "logAlert",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getLatestAlert",
        "outputs": [
            {"name": "decisionID", "type": "bytes32"},
            {"name": "inputHash", "type": "bytes32"},
            {"name": "modelHash", "type": "bytes32"},
            {"name": "isAttack", "type": "bool"},
            {"name": "confidence", "type": "uint8"},
            {"name": "detector", "type": "address"},
            {"name": "timestamp", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "alertCount",
        "outputs": [{"name":"", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs" : [{"name": "detector", "type": "address"}],
        "name": "authoriseDetector",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "detector", "type": "address"}],
        "name": "isAuthorised",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    }
]

class BlockchainClient:
    #Client for interacting with the AlertVerification smart contract
    def __init__(
        self,
        contract_address: str,
        private_key: str,
        rpc_url: str = "http://127.0.0.1:8545", #Hardhat local node default
        model_hash: str = None
    ):
    #connect to the etherum node
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))

        if not self.w3.is_connected():
            raise ConnectionError(f"Blockchain Client could not connect to node at {rpc_url}")

        print(f"Connected at Ethereum Node at {rpc_url}")
        print(f"ChainID: {self.w3.eth.chain_id}")

        self.account = self.w3.eth.account.from_key(private_key)
        print(f"Using account: {self.account.address}")

        self.contract = self.w3.eth.contract(
            address = Web3.to_checksum_address(contract_address),
            abi = ALERT_VERIFICATION_ABI
        )

        print(f"Contract loaded at: {contract_address}")
        self.model_hash = model_hash

    def log_detection(
        self,
        decision_id: str,
        input_hash: str,
        prediction: str,
        confidence: int
    ) -> dict:
    #log detection result to the AlertVerification contract
    #called by detect.py blockchain_log() method

        decision_id_bytes = self._hex_to_bytes32(decision_id)
        input_hash_bytes = self._hex_to_bytes32(input_hash)
        model_hash_bytes = self._hex_to_bytes32(self.model_hash) if self.model_hash \
                else bytes(32)

        is_attack = prediction.lower() == "attack"

        #build transaction
        txn = self.contract.functions.logAlert(
            decision_id_bytes,
            input_hash_bytes,
            model_hash_bytes,
            is_attack,
            int(confidence)
        ).build_transaction({
            "from": self.account.address,
            "nonce": self.w3.eth.get_transaction_count(self.account.address),
            "gas": 200_000,
            "gasPrice": self.w3.eth.gas_price
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

        return {
            "transactionHash" : receipt.transactionHash,
            "blockNumber" : receipt.blockNumber,
            "status" : "success" if receipt.status == 1 else "failed",
            "gasUsed" : receipt.gasUsed
        }
        #Read Methods
    def get_latest_alert(self) -> dict:
        #Retrieve the latest alert stored on-chain
        result = self.contract.functions.getLatestAlert().call()
        return {
            "decision_id": result[0].hex(),
            "input_hash": result[1].hex(),
            "model_hash": result[2].hex(),
            "is_attack": result[3],
            "confidence": result[4],
            "detector": result[5].hex(),
            "timestamp": result[6]
         }
    def get_alert_count(self) -> int:
        #returns the toal number of alerts logged
        return self.contract.functions.alertCount().call()

    def is_authorised(self, address: str) -> bool:
        #check if an address is authorised to log
        return self.contract.functions.isAuthorised(
            Web3.to_checksum_address(address)
        ).call()


    def set_model_hash(self, model_hash: str) -> bytes:
        self.model_hash =  model_hash
        print(f"Model hash updated: {model_hash}")

    @staticmethod
    def _hex_to_bytes32(self, hex_string: str) -> bytes:
        if hex_string is None: 
            return bytes(32)
        
        clean = hex_string.replace("0x","").replace("Ox","")

        clean = clean.strip()

        clean = clean[:64].ljust(64,"0")

        return bytes.fromhex(clean)
#Connection Test
if __name__ == "__main__":
    CONTRACT_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
    PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"

    print("Testing Blockchain Client connection...")
    client = BlockchainClient(
        contract_address = CONTRACT_ADDRESS,
        private_key = PRIVATE_KEY
    )

    print(f"\nAlert Count before: {client.get_alert_count()}")

    print("\nLogging a test detection...")
    receipt = client.log_detection(
        decision_id = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
        input_hash = "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
        prediction = "attack",
        confidence = 87
    )
    print(f"Transaction hash : {receipt['transactionHash'].hex()}")
    print(f"Block Number : {receipt['blockNumber']}")
    print(f"Gas Used : {receipt['gasUsed']}")

    print(f"\nAlert count after: {client.get_alert_count()}")

    print("\nLatest alert on chain:")
    alert = client.get_latest_alert()
    for key, value in alert.items():
        print(f"{key}: {value}")

