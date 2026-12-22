"""Local FastAPI backend for MarketMind AI."""
from __future__ import annotations

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.analytics import overview, product_summary
from src.assistant import answer_question
from src.marketing import strategies
from src.recommendations import recommend
from src.segmentation import segment_customers
from src.forecasting import forecast

app = FastAPI(
    title="MarketMind AI API",
    description="Local analytics and marketing recommendation API.",
    version="1.0.0",
)
MAX_API_ROWS = 20_000


class DatasetRequest(BaseModel):
    records: list[dict] = Field(default_factory=list, description="Transaction rows")


class AssistantRequest(DatasetRequest):
    question: str = Field(min_length=1, max_length=2000)


def _frame(payload: DatasetRequest) -> pd.DataFrame:
    if len(payload.records) > MAX_API_ROWS:
        raise HTTPException(status_code=413, detail=f"Le service accepte au maximum {MAX_API_ROWS:,} lignes par demande.")
    df = pd.DataFrame(payload.records) if payload.records else pd.DataFrame(columns=["CustomerID", "Product", "Quantity", "UnitPrice", "InvoiceDate"])
    if not df.empty:
        required = {"CustomerID", "Product", "Quantity", "UnitPrice", "InvoiceDate"}
        missing = required - set(df.columns)
        if missing:
            raise HTTPException(status_code=422, detail=f"Colonnes obligatoires manquantes : {', '.join(sorted(missing))}")
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
        df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
        df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
        if "DiscountAmount" in df:
            df["DiscountAmount"] = pd.to_numeric(df["DiscountAmount"], errors="coerce").fillna(0)
        df = df.dropna(subset=["CustomerID", "Product", "Quantity", "UnitPrice", "InvoiceDate"])
        df = df[(df.Quantity > 0) & (df.UnitPrice >= 0)]
        if "DiscountAmount" in df:
            df = df[df.DiscountAmount.between(0, df.Quantity * df.UnitPrice)]
    return df


@app.get("/health")
def health():
    return {"status": "ok", "service": "MarketMind AI API"}


@app.post("/analysis/summary")
def analysis_summary(payload: DatasetRequest):
    return overview(_frame(payload))


@app.post("/assistant/ask")
def assistant_ask(payload: AssistantRequest):
    return {"answer": answer_question(payload.question, _frame(payload))}


@app.post("/analysis/products")
def analysis_products(payload: DatasetRequest):
    return product_summary(_frame(payload)).to_dict(orient="records")


@app.post("/recommendations/{customer_id}")
def product_recommendations(customer_id: str, payload: DatasetRequest, limit: int = 5):
    if not 1 <= limit <= 20:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 20")
    df = _frame(payload)
    matches = df.loc[df.CustomerID.astype(str) == str(customer_id), "CustomerID"]
    return recommend(df, matches.iloc[0], limit) if not matches.empty else []


@app.post("/analysis/segments")
def analysis_segments(payload: DatasetRequest):
    clustered, profile, score = segment_customers(_frame(payload))
    return {"segments": profile.to_dict(orient="records"), "silhouette_score": score}


@app.post("/analysis/forecast")
def analysis_forecast(payload: DatasetRequest):
    result = forecast(_frame(payload))
    if result["error"]:
        return {"error": result["error"]}
    result["chart"] = result["chart"].assign(Month=lambda x: x.Month.astype(str)).to_dict(orient="records")
    return result


@app.post("/marketing/strategies")
def marketing_strategies(payload: DatasetRequest):
    return strategies(_frame(payload))
