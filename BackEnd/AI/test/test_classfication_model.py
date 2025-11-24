import joblib
from fastapi import FastAPI
import numpy as np

model = joblib.load("char_calibrated.joblib")

app = FastAPI()
    

@app.get("/test")
def test_model(text: str):
    prob_1 = model.predict_proba([text])[0, 1]
    result = 1 if prob_1 > 0.8903 else 0
    # NumPy 배열을 Python 리스트로 변환하여 JSON 직렬화 가능하게 만듦
    return {"probability": prob_1.tolist(), "result": result}
