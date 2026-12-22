import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from src.analytics import monthly_sales

def forecast(df,horizon=4):
    if "RelativeDay" in df:
        return {"error":"Ce dataset fournit un numéro de jour relatif, sans dates calendrier. Une prévision mensuelle datée ne serait pas fiable.","chart":pd.DataFrame()}
    sales=monthly_sales(df)
    if len(sales)<8:return {"error":"Il faut au moins 8 mois de ventes datées pour établir une prévision chronologique. Ajoutez des dates ou davantage d’historique.","chart":pd.DataFrame()}
    sales=sales.sort_values("Month").reset_index(drop=True); sales["t"]=np.arange(len(sales)); sales["month"]=sales.Month.dt.month
    sales["lag1"]=sales.Revenue.shift(1); sales["lag2"]=sales.Revenue.shift(2); data=sales.dropna().copy()
    if len(data)<6:return {"error":"L’historique est trop court après la préparation des variables de prévision.","chart":pd.DataFrame()}
    split=max(3,int(len(data)*.8)); train=data.iloc[:split]; test=data.iloc[split:]
    model=RandomForestRegressor(n_estimators=150,min_samples_leaf=2,random_state=27)
    model.fit(train[["t","month","lag1","lag2"]],train.Revenue)
    pred=model.predict(test[["t","month","lag1","lag2"]]); mae=float(mean_absolute_error(test.Revenue,pred))
    rows=[{"Month":m,"Revenue":float(v),"Series":"Actual"} for m,v in zip(test.Month,test.Revenue)]+[{"Month":m,"Revenue":float(v),"Series":"Forecast"} for m,v in zip(test.Month,pred)]
    # Retrain on all observed months after the holdout evaluation, then forecast forward.
    future_model=RandomForestRegressor(n_estimators=150,min_samples_leaf=2,random_state=27)
    future_model.fit(data[["t","month","lag1","lag2"]],data.Revenue)
    all_values=list(sales.Revenue); last=sales.Month.iloc[-1]
    for i in range(horizon):
        m=last+pd.offsets.MonthBegin(i+1); t=len(sales)+i
        value=max(0,float(future_model.predict(pd.DataFrame([[t,m.month,all_values[-1],all_values[-2]]],columns=["t","month","lag1","lag2"]))[0]))
        all_values.append(value); rows.append({"Month":m,"Revenue":value,"Series":"Forecast"})
    return {"error":None,"mae":mae,"chart":pd.DataFrame(rows)}
