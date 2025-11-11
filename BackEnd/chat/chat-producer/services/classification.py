from joblib import load
from os import path

model = load(path.join("models", "ml", "char_calibrated.joblib"))

def classification(text):
    prob = model.predict_proba([text])[0, 1]
    result = model.predict([text])[0]
    return prob, result

