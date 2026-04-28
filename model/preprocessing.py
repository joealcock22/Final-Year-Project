#Preprocessing network traffic for training the CNN

#imports 
import pandas as pd 
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split 
import hashlib 
import json 

class NetworkTrafficPreprocessor:
    def __init__(self):
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.feature_names = []

    def load_data(self, filepath):
        #load dataset from CSV
        print(f"loading data from {filepath}...")
        df = pd.read_csv('data/raw/CICIDS2017.csv', low_memory=False)
        print(f"loaded {len(df):,} samples")
        return df 

    def clean_data(self,df):
        #removes invalid values and duplicates
         print("\nCleaningdata...")

         #Removes leading and trailing spaces from column names
         df.columns = df.columns.str.strip()

         original_size = len(df)

        #replace inf values with NaN 
         df = df.replace([np.inf, -np.inf], np.nan)
         
         #drop rows with NaN 
         df = df.dropna()

         #removes duplicates
         df = df.drop_duplicates() 

         removed = original_size - len(df)
         print(f"removed {removed:,} invalid samples ({removed/original_size*100:.2f}%)")
         print(f"remaining: {len(df):,} samples")

         return df 

    def select_features(self, df, label_column='Label'):
        #Method for selecting relevant features for network traffic analysis 

        print("\nselecting features...")

        #remove label column and non-numeric columns 
        X = df.drop(columns=[label_column])
        y = df[label_column]

        #Keeping ONLY numeric columns 
        numeric_columns = X.select_dtypes(include=[np.number]).columns
        X = X[numeric_columns]

        self.feature_names = list(X.columns)
        print(f"Selected {len(self.feature_names)} features")

        return X,y
   
    def encode_labels(self, y, binary = True):
        #encoding the y labels to binary, using it to classify as attack or benign

        print("\nencoding labels...")

        if binary: 
            y_encoded = (y != 'BENIGN').astype(int)
            print("Binary Encoding: 0 = Benign, 1 = Attack")
        
        else: 
            y_encoded = self.label_encoder.fit_transform(y)
            print(f"Multi-Class Encoding: {len(self.label_encoder.classes_)} classes")
            
        return y_encoded
    
    def normalize_features(self, X):
        #normalising features to [0,1] range 

        print("\n normalising features")
        X_normalised = self.scaler.fit_transform(X)
        print(f"normalised to range [{X_normalised.min():.2f}, {X_normalised.max():.2f}]")

        return X_normalised

    def split_data(self, X, y, test_size = 0.2, val_size = 0.1): 
        #splitting data into train/validation/test sets 

        print("\nSplitting data")

        #First Split: train+val vs test 
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y, test_size = test_size, random_state=42, stratify = y
        )

        #Second split: train vs val 
        val_ratio = val_size / (1-test_size)
        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, test_size=val_ratio, random_state=42, stratify= y_temp

        )

        print(f"Training: {len(X_train):} samples ({len(X_train)/len(X)*100:.1f}%)")
        print(f"Validation: {len(X_val):} samples ({len(X_val)/len(X)*100:.1f}%)")
        print(f"Test: {len(X_test):} samples ({len(X_test)/len(X)*100:.1f}%)")

        return X_train, X_val, X_test, y_train, y_val, y_test

    def reshape(self, X):
        #Reshaping data for the CNN
        return X.reshape(X.shape[0], X.shape[1],1)

    def hash_sample(self, features, label, metadata = None):
        #Creating a SHA-256 hash of the training sample for the blockchain
        sample_data = {
            'features': features.tolist() if hasattr(features, 'tolist') else list(features),
            'label': str(label),
            'metadata': metadata or {}
        }

        from clients.Registry_client import TrainingRegistryClient

        registry = TrainingRegistryClient(
            contract_address = "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512",
            private_key =  "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
        )

        sample_hash = self.hash_sample(features, label)
        registry.register(sample_hash)

        sample_json = json.dumps(sample_data, sort_keys=True)
        sample_hash = hashlib.sha256(sample_json.encode()).hexdigest()
        return 'Ox' + sample_hash

    def save_data(self, X_train, X_val, X_test, y_train, y_val, y_test, output_dir = 'data/processed'):
        #Save preprocessed data 
        import os 
        os.makedirs(output_dir, exist_ok=True)

        print(f"\nSaving preprocessed data to {output_dir} /...")
        np.save(f'{output_dir}/X_train.npy', X_train)
        np.save(f'{output_dir}/X_val.npy', X_val)
        np.save(f'{output_dir}/X_test.npy', X_test)
        np.save(f'{output_dir}/y_train.npy', y_train)
        np.save(f'{output_dir}/y_val.npy', y_val)
        np.save(f'{output_dir}/y_test.npy', y_test)
        print("Saved all Datasets!")
    
if __name__ =="__main__":
    preprocessor = NetworkTrafficPreprocessor()

    df = preprocessor.load_data('data/raw/CICIDS2017.csv')
    df = preprocessor.clean_data(df)

    X, y = preprocessor.select_features(df)
    y_encoded = preprocessor.encode_labels(y)
    X_normalised = preprocessor.normalize_features(X)
    X_train, X_val, X_test, y_train, y_val, y_test = preprocessor.split_data(X_normalised, y_encoded)

    X_train = preprocessor.reshape(X_train)
    X_val = preprocessor.reshape(X_val)
    X_test = preprocessor.reshape(X_test)
    preprocessor.save_data(X_train, X_val, X_test, y_train, y_val, y_test)
    print("Preprocessing Complete")

