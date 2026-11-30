import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]))
from ml.predictor import predict_risk
def test_low_risk_has_lower_probability():
    low=predict_risk([95,95,90,88,90,16])
    high=predict_risk([45,35,40,42,45,1])
    assert low['probability'] < high['probability']
