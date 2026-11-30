"""Persisted, deterministic risk classifier with a safe heuristic fallback."""
from pathlib import Path
import joblib
import numpy as np

MODEL_PATH = Path(__file__).with_name("risk_model.joblib")
FEATURES = ["attendance", "assignment_completion", "quiz_marks", "internal_marks", "previous_marks", "study_hours"]

def predict_risk(values):
    x=np.asarray(values,dtype=float).reshape(1,-1)
    x=np.clip(x,[0,0,0,0,0,0],[100,100,100,100,100,80])
    if MODEL_PATH.exists():
        model=joblib.load(MODEL_PATH); probability=float(model.predict_proba(x)[0,1])
    else:
        # Calibrated fallback keeps API available before initial training.
        score=float(0.25*x[0,0]+0.15*x[0,1]+0.15*x[0,2]+0.2*x[0,3]+0.15*x[0,4]+min(x[0,5],20)*0.5)
        probability=float(np.clip((70-score)/70,0.02,0.98))
    performance=round(100*(1-probability),1)
    risk="Critical" if probability>=.75 else "High" if probability>=.5 else "Medium" if probability>=.25 else "Low"
    return {"performance_score":performance,"probability":round(probability,3),"risk_level":risk}
