import joblib
model = joblib.load("char_calibrated.joblib")

prob_1 = model.predict_proba(["내일 회의 일정 잡아줘"])[:, 1]

print(prob_1)
