import pandas as pd
from src.data import load_sample, read_upload
from src.analytics import overview, monthly_sales
from src.segmentation import segment_customers
from src.recommendations import recommend
from src.forecasting import forecast
from src.marketing import strategies
from src.assistant import answer_question

def test_sample_and_overview():
    df=load_sample(); m=overview(df)
    assert len(df)>1000 and m["customers"]==240 and m["revenue"]>0
    assert len(monthly_sales(df))>=8

def test_empty_dataset_starts_at_zero():
    df=load_sample().iloc[0:0].copy()
    m=overview(df)
    assert m["customers"]==0 and m["products"]==0 and m["revenue"]==0 and m["aov"]==0
    assert monthly_sales(df).empty

def test_segmentation_and_recommendations():
    df=load_sample(); clustered,profile,score=segment_customers(df)
    assert len(profile)>=2 and "Segment" in clustered and -1<=score<=1
    counts=df.groupby("CustomerID").Product.nunique()
    customer=counts[counts<df.Product.nunique()].index[0]
    assert recommend(df,customer)

def test_forecast_marketing_assistant():
    df=load_sample(); f=forecast(df)
    assert f["error"] is None and f["mae"]>=0 and len(f["chart"])
    assert strategies(df)
    assert "customers" in answer_question("How many customers?",df)

def test_assistant_handles_french_intents():
    df=load_sample()
    counts=answer_question("Combien de clients et de produits y a-t-il ?",df)
    product=answer_question("Quel produit génère le plus de revenus ?",df)
    assert "240 clients" in counts and "8 produits" in counts
    assert "Tea Sampler" in product and product != counts
    assert answer_question("hi",df).startswith("Hi!")
    assert answer_question("bonjour",df).startswith("Bonjour !")

def test_assistant_recommends_by_need_budget_and_criteria():
    df=load_sample()
    answer=answer_question("Je cherche un produit pour voyager avec un budget de 50 €",df)
    assert "Travel Bottle" in answer
    assert "Budget respecté" in answer
    assert "\\n" not in answer
    cheap=answer_question("I need a cheap product under $100",df)
    assert "suggestions" in cheap.lower() and "prix moyen" not in cheap
    assert "Tea Sampler" in answer_question("Quel produit génère le plus de revenus ?",df)

def test_fastapi_assistant_endpoint_uses_transaction_payload():
    from api import AssistantRequest, assistant_ask
    from src.api_client import _records
    df=load_sample()
    request=AssistantRequest(question="Quel produit génère le plus de revenus ?",records=_records(df))
    assert "Tea Sampler" in assistant_ask(request)["answer"]
    request=AssistantRequest(question="Je cherche un produit pour voyager avec un budget de 50",records=_records(df))
    answer=assistant_ask(request)["answer"]
    assert "Travel Bottle" in answer and "Budget respecté" in answer

def test_upload_cleaning():
    from io import BytesIO
    b=BytesIO(b"CustomerID,Product,Quantity,UnitPrice,InvoiceDate\n1,A,2,3,2024-01-01\n2,B,-1,4,2024-01-01\n")
    b.name="sample.csv"
    clean=read_upload(b)
    assert len(clean)==1 and clean.iloc[0].Quantity==2
