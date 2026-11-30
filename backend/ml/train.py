"""Train the persisted RandomForest model from a CSV of documented FEATURES plus `at_risk`."""
import argparse
from pathlib import Path
import joblib, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .predictor import FEATURES, MODEL_PATH

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("csv"); args=parser.parse_args()
    data=pd.read_csv(args.csv)
    missing=set(FEATURES+["at_risk"])-set(data.columns)
    if missing: raise ValueError(f"Missing columns: {sorted(missing)}")
    model=Pipeline([("impute",SimpleImputer(strategy="median")),("scale",StandardScaler()),("model",RandomForestClassifier(n_estimators=300,max_depth=8,class_weight="balanced",random_state=42))])
    model.fit(data[FEATURES],data["at_risk"].astype(int)); joblib.dump(model,MODEL_PATH); print(f"Saved {MODEL_PATH}")
if __name__=="__main__": main()
