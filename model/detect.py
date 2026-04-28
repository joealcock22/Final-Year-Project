#Network traffic detection with blockchain logging
import sys 
import os 
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import keras
import hashlib
import time
from datetime import datetime
from CNNModel import CNNAnomalyDetector
class RealTimeDetector:
    def __init__(self, model_path = 'model/models/best_model.h5'):
        #intialise detector
        print("initialising real-time detector...")
        self.model = keras.models.load_model(model_path)
        detector = CNNAnomalyDetector()
        self.model_hash = detector.get_model_hash()
        print(f"Model loaded from {model_path}")

    def detect(self, network_features):
        #Detect anomaly from netwotk traffic
        features_reshaped = network_features.reshape(1,-1,1)

        prediction_probs = self.model.predict(features_reshaped, verbose = 0)
        predicted_class = np.argmax(prediction_probs)
        confidence = prediction_probs[0][predicted_class] * 100

        decision_id = '0x' + hashlib.sha256(
            f"{time.time()}{network_features.tobytes()}".encode()
        ).hexdigest()

        result = {
            'decision_id' : decision_id,
            'prediction' : 'benign' if predicted_class == 0 else 'attack',
            'confidence' : confidence,
            'timestamp' : datetime.now().isoformat(),
            'raw_class' : int(predicted_class)
        }

        return result

    def blockchain_log(self, network_features) -> dict:
        from clients.BlockchainClient import BlockchainClient
        from clients.Provenance_client import provenanceClient
        from clients.Party_Client import MultiPartyClient

        self.blockchain = BlockchainClient(
            contract_address = "0x5FbDB2315678afecb367f032d93F642f64180aa3",
            private_key = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80",
            model_hash =  self.model_hash
        )
        self.provenance = provenanceClient(
            contract_address="0x9fE46736679d2D9a65F0992F2272dE9f3c7fa6e0",
            private_key="0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
        )
        self.multiparty = MultiPartyClient(
            contract_address="0xCf7Ed3AccA5a467e9e704C703E8D87F634fB0Fc9",
            private_key="0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
        )


        result = self.detect(network_features)

        input_hash = '0x' + hashlib.sha256(network_features.tobytes()).hexdigest()

        self.provenance.link_detection(
            decision_id=result['decision_id'],
            model_hash = self.model_hash
        )

        print(f"\n{'='*60}")
        print("DETECTION RESULT")
        print(f"\n{'='*60}")
        print(f"Decision ID: {result['decision_id']}")
        print(f"Prediction: {result['prediction']}")
        print(f"Confidence: {result['confidence']:.2f}%")
        print(f"Timestamp: {result['timestamp']}")
        if result['prediction'] == 'Attack':
            self.multiparty.submit_for_validation(result['decision_id'])
            return result
        #log to blockchain
        if hasattr(self, 'blockchain'):
            try:
                print("\nlogging to blockchain...")
                tx_receipt = self.blockchain.log_detection(
                decision_id = result['decision_id'],
                input_hash=input_hash,
                prediction=result['prediction'],
                confidence = int(result['confidence'])
                )
                result['blockchain_tx'] = tx_receipt['transactionHash'].hex()
                print(f"Logged to Blockchain: {result['blockchain_tx']}")
            except Exception as e:
                print(f"Blockchain logging failed: {e}")
        else:
            print("Blockchain Client not initialised - skipped blockchain logging")
        print(f"{'='*60}")
        return result


    def monitor_traffic_stream(self, traffic_generator, duration_seconds = 60):
        print(f"Monitoring network traffic for {duration_seconds} seconds...")
        print(f"{'='*60}")

        start_time = time.time()
        detection_count = 0
        attack_count = 0

        for features in traffic_generator:
            if time.time() - start_time > duration_seconds:
                break

            result = self.detect(features)
            detection_count += 1

            if result['prediction'] == 'Attack':
                attack_count += 1
                print(f"ATTACK DETECTED! Confidence: {result['confidence']:.2f}%")

            time.sleep(0.1)

        print(f"\n{'='*60}")
        print("MONITORING SUMMARY")
        print(f"{'='*60}")
        print(f"Total Detections: {detection_count}")
        print(f"Attacks Detected: {attack_count}")
        print(f"Attack Rate: {attack_count / detection_count * 100:.2f}%")
        print(f"{'='*60}")

if __name__ == '__main__':
    detector = RealTimeDetector('model/models/best_model.h5')

    print("\nTesting with dummy data...")

    dummy_features = np.random.rand(78)

    result = detector.blockchain_log(dummy_features)

    print("\n Detection Test Complete")
