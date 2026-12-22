import pandas as pd

def usable(df):
    x=df.copy()
    gross=pd.to_numeric(x.Quantity,errors="coerce")*pd.to_numeric(x.UnitPrice,errors="coerce")
    if "DiscountAmount" in x:
        discount=pd.to_numeric(x["DiscountAmount"],errors="coerce").fillna(0)
        x["Revenue"]=gross-discount
    else:
        x["Revenue"]=gross
    x["InvoiceDate"]=pd.to_datetime(x.InvoiceDate,errors="coerce")
    return x.dropna(subset=["Revenue"])

def overview(df):
    x=usable(df); orders=x.groupby("CustomerID").size() if "CustomerID" in x else pd.Series(dtype=float)
    if "InvoiceID" in x and x.InvoiceID.notna().any():
        invoice_count=int(x.InvoiceID.nunique())
    else:
        invoice_count=x.groupby(["CustomerID",x.InvoiceDate.dt.date]).ngroups if "CustomerID" in x else 0
    revenue=x.Revenue.sum(); aov=revenue/max(invoice_count,1)
    return {"customers":int(x.CustomerID.nunique()) if "CustomerID" in x else 0,"products":int(x.Product.nunique()) if "Product" in x else 0,"revenue":float(revenue),"aov":float(aov),"insight":f"{x.Product.nunique()} produits ont généré {revenue:,.0f} dans l’unité de prix du fichier sur {invoice_count:,} commandes. Consultez les pages produits et segments pour repérer les achats répétés."}

def monthly_sales(df):
    x=usable(df).dropna(subset=["InvoiceDate"])
    if "RelativeDay" in x:
        relative_day=pd.to_numeric(x["RelativeDay"],errors="coerce")
        x=x.loc[relative_day.notna()].copy()
        x["Month"]=((relative_day.loc[x.index].astype(int)-1)//30+1).astype(int)
    else:
        x["Month"]=x.InvoiceDate.dt.to_period("M").dt.to_timestamp()
    return x.groupby("Month",as_index=False).Revenue.sum()

def product_summary(df):
    x=usable(df)
    return x.groupby("Product",as_index=False).agg(Units=("Quantity","sum"),Revenue=("Revenue","sum"),Customers=("CustomerID","nunique")).sort_values("Revenue",ascending=False)

def category_summary(df):
    if "Category" not in df or df.empty:
        return pd.DataFrame(columns=["Category","Units","Revenue","Products","Customers"])
    x=usable(df).dropna(subset=["Category"])
    if x.empty:
        return pd.DataFrame(columns=["Category","Units","Revenue","Products","Customers"])
    return x.groupby("Category",as_index=False).agg(
        Units=("Quantity","sum"),
        Revenue=("Revenue","sum"),
        Products=("Product","nunique"),
        Customers=("CustomerID","nunique"),
    ).sort_values("Revenue",ascending=False)
