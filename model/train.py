#Training the CNN model on the Network Traffic Data

import numpy as np
from CNNModel import CNNAnomalyDetector
import keras 
import matplotlib.pyplot as plt
import os

def load_data(data_dir = 'data/processed'):
    #Load preprocessed data from .npy files
    print(f'Loading preprocessed data from {data_dir}/...')

    X_train = np.load(f'{data_dir}/X_train.npy')
    X_val = np.load(f'{data_dir}/X_val.npy')
    X_test = np.load(f'{data_dir}/X_test.npy')
    y_train = np.load(f'{data_dir}/y_train.npy')
    y_val = np.load(f'{data_dir}/y_val.npy')
    y_test = np.load(f'{data_dir}/y_test.npy')

    print(f'Training: {X_train.shape}')
    print(f'Validation: {X_val.shape}')
    print(f"Testing: {X_test.shape}")

    return X_train, X_val, X_test, y_train, y_val, y_test

def train_model(epochs = 50, batch_size = 128):
    #Train the CNN model
    print('='*60)
    print('CNN ANOMALY DETECTOR - TRAINING')
    print('='*60)

    #load data
    X_train, X_val, X_test, y_train, y_val, y_test = load_data()

    #Build model
    print("\nBuilding CNN model...")
    input_shape = (X_train.shape[1], 1)
    num_classes = len(np.unique(y_train))

    detector = CNNAnomalyDetector(input_shape = input_shape, num_classes = num_classes)
    detector.summary()

    #calculate class weights for imbalanced data
    from sklearn.utils.class_weight import compute_class_weight
    class_weights = compute_class_weight(
        'balanced',
        classes = np.unique(y_train),
        y = y_train
    )

    class_weight_dict = dict(enumerate(class_weights))
    print(f"\nClass weights: {class_weight_dict}")

    #Callbacks
    os.makedirs('models', exist_ok = True)
    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor = 'val_loss',
            patience = 10,
            restore_best_weights=True,
            verbose = 1
        ),

        keras.callbacks.ModelCheckpoint(
            'models/best_model.h5',
            monitor = 'val_accuracy',
            save_best_only = True,
            verbose = 1
        ),

        keras.callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor =0.5,
            patience = 5,
            min_lr = 0.00001,
            verbose = 1
        ),

        keras.callbacks.CSVLogger('models/training_log.csv')

     ]
    #Begin Train
    print(f"\n{'='*60}")
    print("TRAINING STARTED")
    print(f"\n{'='*60}")

    history = detector.model.fit(
        X_train, y_train,
        validation_data = (X_val, y_val),
        epochs = epochs,
        batch_size = batch_size,
        class_weight = class_weight_dict,
        callbacks = callbacks,
        verbose = 1
    )

    test_results = detector.model.evaluate(X_test, y_test, verbose = 1)
    test_loss = test_results[0]
    test_acc = test_results[1]
    
    print(f"\n{'='*60}")
    print("FINAL RESULTS:")
    print(f"\n{'='*60}")
    print(f"Test loss: {test_loss: .4f}")
    print(f"Test accuracy: {test_acc:.2f}")
    print(f"\n{'='*60}")

    try:
        import sys 
        sys.path.append(os.path.dirname(__file__),'..')
        from clients.Provenance_client import provenanceClient
    
        provenance = provenanceClient(
            contract_address = "0x9fE46736679d2D9a65F0992F2272dE9f3c7fa6e0",
            private_key = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
        )
        provenance.register_model(
            model_hash=model_hash,
            dataset_hash="0x0000000000000000000000000000000000000000000000000000000000000000",
            accuracy = float(test_acc),
        )
        print("Model Registered successfully")
    except Exception as e:
        print(f"Blockchain Registration Skipped: {e}")
        print("Run deployment first")

    #Plot training history
    plot_training_history(history)

    #Get the model hash for the blockchain
    model_hash = detector.get_model_hash()
    print(f"\nModel hash for blockchain: {model_hash}")

    #Save Metadata
    metadata = {
        'model_hash': model_hash,
        'test_acc': float(test_acc),
        'epochs_trained': len(history.history['accuracy']),
        'training_samples': len(X_train),
        'validation_samples': len(X_val),
        'test_samples': len(X_test),
        'input_shape': input_shape,
        'num_classes': num_classes
    }

    import json
    with open('models/model_metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    print("Model metadata saved!")

    return detector, history

def plot_training_history(history):
    #Plot Training curves
    fig, axes = plt.subplots(1,2, figsize = (15,5))

    #accuracy
    axes[0].plot(history.history['accuracy'], label='Train', linewidth = 2)
    axes[0].plot(history.history['val_accuracy'], label = 'Validation', linewidth = 2)
    axes[0].set_title('Model Accuracy', fontsize = 14, fontweight = 'bold')
    axes[0].set_xlabel('Epoch')
    axes[0].set_ylabel('accuracy')
    axes[0].legend()
    axes[0].grid(True, alpha = 0.3)

    #loss
    axes[1].plot(history.history['loss'], label = 'train', linewidth = 2)
    axes[1].plot(history.history['val_loss'], label = 'validation', linewidth = 2)
    axes[1].set_title('Model loss', fontsize = 14, fontweight = 'bold')
    axes[1].set_xlabel('Epoch')
    axes[1].set_ylabel('Loss')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('models/training_history.png', dpi =300, bbox_inches ='tight')
    print("\nTraining plots saved to models/training_history.png")
    plt.close()

if __name__ == "__main__":
    #Train the Model 
    detector, history = train_model(epochs= 50, batch_size= 128)



