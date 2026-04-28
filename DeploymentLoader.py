#Reads the deployment addresses from deployments/localhost.json
#initialises all clients in one place

import json
import os

from clients.BlockchainClient import BlockchainClient
from clients.Registry_client import TrainingRegistryClient
from clients.Provenance_client import provenanceClient
from clients.Party_Client import MultiPartyClient
from clients.Threat_Client import ThreatIntelClient

def load_deployment(network: str = 'localhost') -> dict:
    #load contract addresses from deployment
    deployment_path = os.path.join(
        os.path.dirname(__file__),
        "deployments",
        f"{network}.json"
    )

    if not os.path.exists(deployment_path):
        raise FileNotFoundError(
            f"Deployment not found: {deployment_path}\n"
            f"Run the hardhat deploy script first: \n"
            f" npx hardhat node \n"
            f" npx hardhat run scripts/deploy.js --network localhost"
        )

    with open(deployment_path, "r") as f:
        deployment = json.load(f)

    print(f"Loaded Deployment from {deployment_path}")
    print(f" Network : {deployment['network']}")
    print(f" Chain ID : {deployment['chainID']}")
    print(f" Deployed At : {deployment['deployedAt']}")
    print(f" Deployed By : {deployment['deployedBy']}")

    return deployment

def load_clients(
private_key: str,
network: str = 'localhost',
rpc_url: str = "http://127.0.0.1:8545",
model_hash: str = None
) -> dict:
    deployment = load_deployment(network)
    contracts = deployment["contracts"]

    print("\nInitialising Blockchain Clients")
    print("="*(50))

    #AlertVerification
    print("\n[1/5] AlertVerification")
    alert_client = BlockchainClient(
        contract_address = contracts["AlertVerification"],
        private_key = private_key,
        rpc_url = rpc_url,
        model_hash = model_hash
    )

    print("[2/5] TrainingDataRegistry")
    registry_client = TrainingRegistryClient(
        contract_address = contracts["trainingDataRegistry"],
        private_key = private_key,
        rpc_url = rpc_url
    )

    print("[3/5] DecisionProvenance")
    provenance_client = provenanceClient(
        contract_address = contracts["DecisionProvenance"],
        private_key = private_key,
        rpc_url = rpc_url
    )

    print("[4/5] MultiPartyValidation")
    party_client = MultiPartyClient(
        contract_address = contracts["MultiPartyValidation"],
        private_key = private_key,
        rpc_url = rpc_url
    )

    print("[5/5] ThreatIntelligenceSharing")
    threat_client = ThreatIntelClient(
        contract_address = contracts["ThreatIntelligenceSharing"],
        private_key = private_key,
        rpc_url = rpc_url
    )

    print("="*(50))
    print("All clients initialised successfully")
    print("="*(50))

    return {
        "alert" : alert_client,
        "registry" : registry_client,
        "provenance" : provenance_client,
        "multiparty" : party_client,
        "threat_intel" : threat_client
    }

def print_deployment_summary(network: str = "localhost"):
    deployment = load_deployment(network)
    contracts = deployment["contracts"]

    print("="*(60))
    print("CONTRACT DEPLOYED ADDRESSES")
    print("="*(60))
    
    if isinstance(contracts, dict):
        for name, address in contracts.items():
            print(f" {name.ljust(30)} : {address}")
    else:
        print(f" Contracts: {contracts}")

    print("="*60)


#Verify all clients load correctly
if __name__ == "__main__":
    PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"

    print_deployment_summary()

    clients = load_clients(private_key=PRIVATE_KEY)

    print("\nRunning quick connectivity checks...")

    alert_count = clients["alert"].get_alert_count()
    print(f"\nAlertVerification     - alert count :  {alert_count}")

    sample_count = clients["registry"].get_sample_count()
    print(f"trainingDataRegistry    - sample count : {sample_count}")

    model_count = clients["provenance"].get_model_count()
    print(f"DecisionProvenance  - model count : {model_count}")

    validators = clients["multiparty"].get_validators()
    print(f"MultiPartyValidation    - validators : {len(validators)} registered")

    stats = clients["threat_intel"].get_stats()
    print(f"ThreatIntelSharing  - threat count : {stats['total_threats']}")

    print("\nAll clients connected and responding correctly")

