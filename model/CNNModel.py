# defines the CNN model architecture for network intrusion detection

#importing key libraries
import tensorflow as tf
import keras 
from keras import layers
import numpy as np
import hashlib

#initialising CNN model
class CNNAnomalyDetector:
    def __init__(self, input_shape=(43,1), num_classes=2):
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.model = self._build_model()

    #building the CNN architecture
    #Architecture: 3 convolutional blocks for feature extraction, 2 dense layers for classification and a dropout for regularisation
    def _build_model(self):
        model = keras.Sequential([
           layers.Input(shape=self.input_shape),

            #Convolutional Block 1
            layers.Conv1D(32, kernel_size = 3, activation = 'relu', padding = 'same'),
            layers.BatchNormalization(),
            layers.MaxPooling1D(pool_size = 2),
            layers.Dropout(0.3),

            #Convolutional Block 2
            layers.Conv1D(64, kernel_size = 3, activation = 'relu', padding = 'same'),
            layers.BatchNormalization(),
            layers.MaxPooling1D(pool_size = 2),
            layers.Dropout(0.3),

            #Convolutional Block 3
            layers.Conv1D(128, kernel_size = 3, activation = 'relu', padding = 'same'),
            layers.BatchNormalization(),
            layers.MaxPooling1D(pool_size = 2),
            layers.Dropout(0.4),

            #Flatten for dense layers
            layers.Flatten(),

            #Dense Block
            layers.Dense(256, activation = 'relu'),
            layers.Dropout(0.5),
            layers.Dense(128, activation = 'relu'),
            layers.Dropout(0.5),

            #Output layer
            layers.Dense(self.num_classes, activation = 'softmax')
        ])
        #Compile model
        model.compile(
            optimizer = keras.optimizers.Adam(learning_rate = 0.001),
            loss = 'sparse_categorical_crossentropy',
            metrics = [
                'accuracy',
                keras.metrics.SparseCategoricalAccuracy(name = 'sparse_accuracy')
                 ]
        )

        return model

    def get_model_hash(self):
        #generates SHA-256 of hash model weights for blockchain
        weights = self.model.get_weights()
        weights_bytes = ''.join([w.tobytes().hex() for w in weights])
        model_hash = hashlib.sha256(weights_bytes.encode()).hexdigest()
        return 'Ox' + model_hash

    def summary (self):
        return self.model.summary()

    def save(self, filepath):
        self.model.save(filepath)
        print(f"model saved to {filepath}")
        return self

if __name__ == "__main__":
    print("Building CNN Anomaly Detection...")
    detector = CNNAnomalyDetector(input_shape=(43,1), num_classes=2)
    detector.summary()
    print(f"\nModel hash: {detector.get_model_hash()}")


