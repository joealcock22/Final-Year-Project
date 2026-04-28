#test the trained model 
import numpy as np 
import keras 
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns

def load_test_data(data_dir = 'data/processed'):
    print("loading test data...")
    X_test = np.load(f'{data_dir}/X_test.npy')
    y_test = np.load(f'{data_dir}/y_test.npy')
    print(f'Test data: {X_test.shape}')
    return X_test, y_test

def evaluate_model(model_path = 'models/best_model.h5'):
    #evaluate trained model on test set 
    print("="*60)
    print("CNN MODEL EVALUATION")
    print("="*60)

    #Load Model 
    print(f"\nLoding Model from {model_path}...")
    model = keras.models.load_model(model_path)
    print("Model Loaded!")

    #Load test data
    X_test, y_test = load_test_data()

    #Make predicitons 
    print("\nMaking predictions on test set")
    y_pred_probs = model.predict(X_test, verbose = 1)
    y_pred = np.argmax(y_pred_probs, axis = 1)

    #calcualte metrics 
    print(f"\n{'='*60}")
    print("CLASSIFICATION REPORT")
    print(f"\n{'='*60}")

    class_names = ['Benign', 'Attack'] 
    print(classification_report(y_test, y_pred, target_names= class_names))
    
    print(f"\n{'='*60}")
    print("CONFUSION MATRIX")
    print(f"\n{'='*60}")

    cm = confusion_matrix(y_test, y_pred)
    print(cm)

    #Plot confusion matrix 
    plt.figure(figsize = (8,6))
    sns.heatmap(cm, annot = True, fmt = 'd', cmap = 'Blues', xticklabels = class_names, yticklabels = class_names)
    plt.title('Confusion matrix', fontsize = 16, fontweight = 'bold')
    plt.ylabel('True Label')
    plt.xlabel("Predicted label")
    plt.tight_layout()
    plt.savefig('models/confusion_matrix.png', dpi = 300)
    print("\nconfusion matrix saved to models/confusion_matrix.png")
    plt.close()

    tn,fp,fn,tp = cm.ravel()

    accuracy = (tp + tn) / (tp + tn + fp + fn)
    precision = tp / (tp + fp) if (tp+fp) > 0 else 0 
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0 
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision+recall) > 0 else 0 
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0 

    print(f"\n{'='*60}")
    print("DETAILED METRICS")
    print(f"\n{'='*60}")
    print(f"True positives: {tp:,}")
    print(f"True negatives: {tn:,}")
    print(f"False Positives: {fp:,}")
    print(f"False Negatives: {fn:,}")
    print(f"\nAccuracy: {accuracy * 100:.2f}%")
    print(f"Precision: {precision * 100:.2f}%")
    print(f"Recall: {recall * 100:.2f}%")
    print(f"F1-Score: {f1_score * 100:.2f}%")
    print(f"False Positive Rate: {fpr *100:.2f}%")
    print(f"{'='*60}")

    return {
        'accuracy' : accuracy,
        'precision' : precision, 
        'recall' : recall,
        'f1_score' : f1_score,
        'confusion_matrix' : cm 
    }

def test_single_sample(model_path = 'models/best_model.h5'):
    #test model on a single sample
    print("\nTesting single sample...")

    #load 
    model = keras.models.load_model(model_path)

    X_test, y_test = load_test_data()
    
    index = np.random.randint(0, len(X_test))

    sample = X_test[index:index+1]
    true_label = int(y_test[index])

    prediction_probs = model.predict(sample, verbose = 0)
    predicted_class = np.argmax(prediction_probs)
    confidence = prediction_probs[0][predicted_class]

    print(f"\nTrue label: {true_label} ({'Benign' if true_label == 0 else 'Attack'}")
    print(f"\nPredicted: {predicted_class} ({'Benign' if predicted_class ==  0 else 'Attack'})")
    print(f"\nConfidence: {confidence*100:.2f}%")
    print(f"\nResult: {'CORRECT' if predicted_class == true_label else 'INCORRECT'}")

if __name__ == '__main__':
    results = evaluate_model()

    test_single_sample()

