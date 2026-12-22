import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from src.analytics import usable

def segment_customers(df):
    x=usable(df)
    if "CustomerID" not in x or x.CustomerID.nunique()<4: return pd.DataFrame(),pd.DataFrame(),0.0
    order_feature=("InvoiceID","nunique") if "InvoiceID" in x else ("InvoiceDate","nunique")
    agg=x.groupby("CustomerID").agg(Orders=order_feature,Revenue=("Revenue","sum"),Units=("Quantity","sum"),LastPurchase=("InvoiceDate","max")).dropna()
    if len(agg)<4:return pd.DataFrame(),pd.DataFrame(),0.0
    features=agg[["Orders","Revenue","Units"]].copy()
    z=StandardScaler().fit_transform(features)
    k=min(4,len(agg)-1); labels=KMeans(n_clusters=k,random_state=27,n_init=10).fit_predict(z)
    agg["Cluster"]=labels
    means=agg.groupby("Cluster")[["Orders","Revenue","Units"]].mean()
    order=means.Revenue.rank(method="first",ascending=False).astype(int)
    names={idx:("Clients à forte valeur" if rank==1 else "Clients réguliers" if means.loc[idx,"Orders"]>=means.Orders.median() else "Clients à développer" if means.loc[idx,"Revenue"]>=means.Revenue.median() else "Clients occasionnels") for idx,rank in order.items()}
    agg["Segment"]=agg.Cluster.map(names)
    profile=agg.groupby("Segment",as_index=False).agg(Customers=("Revenue","size"),Orders=("Orders","mean"),Revenue=("Revenue","mean"),Units=("Units","mean"))
    profile["Avg order value"]=profile.Revenue/profile.Orders.clip(lower=1)
    silhouette=float(silhouette_score(z,labels)) if 1<len(set(labels))<len(z) else 0.0
    return agg.reset_index(),profile.sort_values("Revenue",ascending=False),silhouette
