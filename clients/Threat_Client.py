#threat_client
#connects detect,py to ThreatIntelligenceSharing

from web3 import Web3
import hashlib

THREAT_INTEL_ABI = [
    {
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "constructor"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "threatID", "type": "bytes32"},
            {"indexed": True, "name": "attackPatternHash", "type": "bytes32"},
            {"indexed": False, "name": "attackCategory", "type": "uint8"},
            {"indexed": False, "name": "severityScore", "type": "uint8"},
            {"indexed": False, "name": "sharedBy", "type": "address"},
            {"indexed": False, "name": "sharedAt", "type": "uint256"}
        ],
        "name": "ThreatShared",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True,  "name": "organisation", "type": "address"},
            {"indexed": False, "name": "name",         "type": "string"},
            {"indexed": False, "name": "timestamp",    "type": "uint256"}
        ],
        "name": "OrganisationRegistered",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True,  "name": "organisation", "type": "address"},
            {"indexed": False, "name": "timestamp",    "type": "uint256"}
        ],
        "name": "OrganisationRemoved",
        "type": "event"
    },
    {
        "inputs": [
            {"name": "attackPatternHash", "type": "bytes32"},
            {"name": "targetSectorHash",  "type": "bytes32"},
            {"name": "attackCategory",    "type": "uint8"},
            {"name": "severityScore",     "type": "uint8"},
            {"name": "detectionTime",     "type": "uint256"}
        ],
        "name": "shareThreat",
        "outputs": [{"name": "threatId", "type": "bytes32"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "threatId", "type": "bytes32"}],
        "name": "getThreat",
        "outputs": [
            {"name": "sourceOrgHash",     "type": "bytes32"},
            {"name": "attackPatternHash", "type": "bytes32"},
            {"name": "targetSectorHash",  "type": "bytes32"},
            {"name": "attackCategory",    "type": "uint8"},
            {"name": "severityScore",     "type": "uint8"},
            {"name": "detectionTime",     "type": "uint256"},
            {"name": "sharedAt",          "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getAllThreatIds",
        "outputs": [{"name": "", "type": "bytes32[]"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "offset", "type": "uint256"},
            {"name": "limit",  "type": "uint256"}
        ],
        "name": "getThreatIdsPaginated",
        "outputs": [{"name": "page", "type": "bytes32[]"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "attackPatternHash", "type": "bytes32"}],
        "name": "isKnownPattern",
        "outputs": [
            {"name": "found",            "type": "bool"},
            {"name": "matchingThreatId", "type": "bytes32"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "organisation", "type": "address"},
            {"name": "name",         "type": "string"}
        ],
        "name": "registerOrganisation",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "organisation", "type": "address"}],
        "name": "removeOrganisation",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "organisation", "type": "address"}],
        "name": "isRegistered",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getStats",
        "outputs": [
            {"name": "totalThreats",       "type": "uint256"},
            {"name": "totalOrganisations", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "threatCount",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "organisationCount",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]

ATTACK_CATEGORIES = {
    "unknown": 0,
    "ddos": 1,
    "portscan": 2,
    "bruteforce": 3,
    "webattack": 4,
    "infiltration": 5,
    "botnet": 6,
    "others": 7
}

ATTACK_CATEGORY_NAMES = {v: k for k, v in ATTACK_CATEGORIES.items()}


class ThreatIntelClient:
    def __init__(
        self,
        contract_address: str,
        private_key: str,
        rpc_url: str = "http://127.0.0.1:8545"
    ):

        self.w3 = Web3(Web3.HTTPProvider(rpc_url))

        if not self.w3.is_connected():
            raise ConnectionError(
                f"ThreatIntelClient: could not connect to node at {rpc_url}"
                )

        print(f"connected to ethereum node at {rpc_url}")
        print(f"ChainID: {self.w3.eth.chain_id}")

        self.account = self.w3.eth.account.from_key(private_key)
        print(f"using account: {self.account.address}")

        self.contract = self.w3.eth.contract(
            address = Web3.to_checksum_address(contract_address),
            abi = THREAT_INTEL_ABI
        )

        print(f"contract loaded at {contract_address}")

    #Core Method
    def share_threat(
        self,
        attack_pattern: str,
        target_sector: str,
        attack_category: str,
        severity_score: str,
        detection_time: str
    ) -> dict:
    #share an anonymised threat detection on chain
        attack_pattern_hash = self.hash_sensitive_field(attack_pattern)
        target_sector_hash = self.hash_sensitive_field(target_sector)

        category_int = ATTACK_CATEGORIES.get(attack_category.lower(), 0)

        txn = self.contract.functions.shareThreat(
            attack_pattern_hash,
            target_sector_hash,
            category_int,
            severity_score,
            detection_time
        ).build_transaction({
            "from": self.account.address,
            "nonce": self.w3.eth.get_transaction_count(self.account.address),
            "gas": 250_000,
            "gasPrice": self.w3.eth.gas_price
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

        threat_id = None
        try:
            logs = self.contract.events.ThreatShared().process_receipt(receipt)
            if logs:
                threat_id = logs[0]["args"]["threatID"].hex()
        except Exception:
            pass


        print(f"Threat shared on-chain")
        print(f"Category: {attack_category}")
        print(f"Severity: {severity_score}/10")
        print(f"Threat ID: {threat_id}")

        return{
            "transactionHash": receipt.transactionHash,
            "blockNumber": receipt.blockNumber,
            "status": "success" if receipt.status == 1 else "failed",
            "gasUsed": receipt.gasUsed,
            "threatID": threat_id
        }


    def get_threat(self, threat_id: str) -> dict:
        #retrieve threat record by id
        threat_id_bytes = self._hex_to_bytes32(threat_id)
        result = self.contract.functions.getThreat(threat_id_bytes).call(
            {"from": self.account.address}
        )

        return {
            "source_org_hash": result[0].hex(),
            "attack_pattern_hash": result[1].hex(),
            "target_sector_hash": result[2].hex(),
            "attack_category": ATTACK_CATEGORY_NAMES.get(result[3], "unknown"),
            "severity_score": result[4],
            "detection_time": result[5],
            "shared_at": result[6]
        }

    def get_all_threat_ids(self) -> list:
        #returns all threat ids
        result = self.contract.functions.getAllThreatIDs().call(
            {"from": self.account.address}
        )
        return[t.hex() for t in result]

    def get_threats_paginated(self,offset: int = 0, limit: int= 10)-> list:
        result = self.contract.functions.getThreatIDsPaginated(
            offset,limit
        ).call({"from": self.account.address})
        return[t.hex() for t in result]

    def is_known_pattern(self, attack_pattern: str) -> dict:
        pattern_hash = self.hash_sensitive_field(attack_pattern)
        result = self.contract.functions.isKnownPattern(pattern_hash).call(
            {"from": self.account.address}
        )
        return{
            "found": result[0],
            "matching_threat_id": result[1].hex() if result[0] else None
        }

    def get_stats(self) -> dict:
        result = self.contract.functions.getStats().call()
        return{
            "total_threats": result[0],
            "total_organisations": result[1]
        }

    def is_registered(self, address: str) -> bool:
        return self.contract.functions.isRegistered(
            Web3.to_checksum_address(address)
        ).call()

    @staticmethod
    def hash_sensitive_field(raw_value: str) -> bytes:
        hash_hex = hashlib.sha256(raw_value.encode()).hexdigest()
        return bytes.fromhex(hash_hex)

    @staticmethod
    def _hex_to_bytes32(self, hex_string: str) -> bytes:
        if hex_string is None: 
            return bytes(32)
        
        clean = hex_string.replace("0x","").replace("Ox","")

        clean = clean.strip()

        clean = clean[:64].ljust(64,"0")

        return bytes.fromhex(clean)


if __name__ == "__main__":
    import time

    CONTRACT_ADDRESS = "0xDc64a140Aa3E981100a9becA4E685f962f0cF6C9"
    PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"

    print("Testing ThreatIntelClient connection...")
    client = ThreatIntelClient(
        contract_address=CONTRACT_ADDRESS,
        private_key=PRIVATE_KEY
    )

    print(f"\nStats before: {client.get_stats()}")

    print("\nSharing a test threat...")
    receipt = client.share_threat(
        attack_pattern= "SYN_FLOOD_PORT_80",
        target_sector = "finance",
        attack_category= "ddos",
        severity_score= 8,
        detection_time= int(time.time()) - 3600
    )

    print(f"Status : {receipt['status']}")
    print(f"ThreatID : {receipt['threatID']}")

    print(f"\nStats after {client.get_stats()}")


    print("\nChecking if pattern is known...")
    known = client.is_known_pattern("SYN_FLOOD_PORT_80")
    print(f"Found: {known['found']}, ThreatID: {known['matching_threat_id']}")

    print("\nAll threat IDs:")
    ids = client.get_all_threat_ids()
    for tid in ids:
        print(f" {tid}")
        details = client.get_threat(tid)
        for key, value in details.items():
            print(f" {key}: {value}")



