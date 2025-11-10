import joblib
model = joblib.load("char_calibrated.joblib")

prob_1 = model.predict_proba(["오늘 밤에 색감 체크 가능하신가요?"])[0, :1]

print(prob_1)
