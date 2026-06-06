from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd
import numpy as np

# Importaciones de los módulos pesados
from ml_models.iv_predictor import IVDirectionPredictor
from ml_models.iv_regressor import IVValueRegressor
from pricing.montecarlo import QuantumMonteCarloPricer
from pricing.classic_montecarlo import classic_monte_carlo_price
from pricing.binomial import binomial_tree_price

app = FastAPI(title="Quant Engine API")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

@app.get("/api/ml/classification")
def ml_classification(ticker: str):
    try:
        df_hist = yf.download(ticker, period="1y", progress=False)
        if isinstance(df_hist.columns, pd.MultiIndex):
            df_hist.columns = df_hist.columns.get_level_values(0)
            
        predictor = IVDirectionPredictor(model_type='random_forest', n_estimators=100)
        df_features = predictor.engineer_features(df_hist, target_horizon=5)
        metrics = predictor.train(df_features)
        pred_class, prob_up = predictor.predict_latest(df_features)
        importances = predictor.get_feature_importances()
        
        return {
            "metrics": {k: float(v) for k, v in metrics.items()},
            "pred_class": int(pred_class),
            "prob_up": float(prob_up),
            "importances": {k: float(v) for k, v in importances.items()}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/ml/regression")
def ml_regression(ticker: str):
    try:
        df_hist = yf.download(ticker, period="1y", progress=False)
        if isinstance(df_hist.columns, pd.MultiIndex):
            df_hist.columns = df_hist.columns.get_level_values(0)
            
        regressor = IVValueRegressor(n_estimators=100)
        df_feat_reg = regressor.engineer_features(df_hist, target_horizon=5)
        metrics_reg = regressor.train(df_feat_reg)
        predicted_val = regressor.predict_latest(df_feat_reg)
        current_val = df_feat_reg['Parkinson_Proxy'].iloc[-1]
        importances = regressor.get_feature_importances()
        
        return {
            "metrics": {k: float(v) for k, v in metrics_reg.items()},
            "predicted_val": float(predicted_val),
            "current_val": float(current_val),
            "importances": {k: float(v) for k, v in importances.items()}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/pricing/quantum")
def calc_quantum(s: float, k: float, t: float, r: float, sigma: float, qubits: int = 5):
    try:
        pricer = QuantumMonteCarloPricer(spot=s, strike=k, rate=r, vol=sigma, dte=t, num_qubits=qubits)
        res = pricer.price_european_call()
        S_T, probs = pricer._get_lognormal_distribution()
        
        # Simulaciones Clásicas de Benchmark
        mc = classic_monte_carlo_price(spot=s, strike=k, rate=r, vol=sigma, dte=t, paths=100000, option_type='call')
        b_euro = binomial_tree_price(spot=s, strike=k, rate=r, vol=sigma, dte=t, steps=150, option_type='call', exercise_type='european')
        b_amer = binomial_tree_price(spot=s, strike=k, rate=r, vol=sigma, dte=t, steps=150, option_type='call', exercise_type='american')
        
        return {
            "quantum_price": float(res['quantum_price']),
            "qubits_used": int(res['qubits_used']),
            "quantum_states": int(res['quantum_states']),
            "s_t": S_T.tolist(),
            "probs": probs.tolist(),
            "classic_mc": float(mc),
            "binomial_euro": float(b_euro),
            "binomial_amer": float(b_amer)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health():
    return {"status": "ok"}