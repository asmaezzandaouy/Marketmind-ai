from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np

REQUIRED={"CustomerID","Product","Quantity","UnitPrice","InvoiceDate"}
MAX_UPLOAD_ROWS=20000
DUNNHUMBY_ROWS=2_595_732
DUNNHUMBY_FOOD_DEPARTMENTS={
    "CHEF SHOPPE","DAIRY DELI","DELI","DELI/SNACK BAR","FROZEN GROCERY",
    "GRO BAKERY","GROCERY","MEAT","MEAT-PCKGD","MEAT-WHSE","NUTRITION",
    "PASTRY","PORK","PROD-WHS SALES","PRODUCE","SALAD BAR","SEAFOOD","SEAFOOD-PCKGD",
}

def normalize_upload_columns(df):
    aliases={
        "customer id":"CustomerID","customer_id":"CustomerID",
        "sku":"Product","description":"Product","product name":"Product","product_name":"Product",
        "price":"UnitPrice","unit_price":"UnitPrice",
        "qty_ordered":"Quantity","product_quantity":"Quantity",
        "created_at":"InvoiceDate","date of order":"InvoiceDate","order date":"InvoiceDate","order_date":"InvoiceDate","date":"InvoiceDate","invoicedate":"InvoiceDate",
        "category_name_1":"Category","product_category":"Category","product category":"Category",
        "sub-category":"SubCategory","sub_category":"SubCategory",
        "increment_id":"InvoiceID","invoice":"InvoiceID","invoice no":"InvoiceID","invoiceno":"InvoiceID","order id":"InvoiceID","order_id":"InvoiceID",
        "discount_amount":"DiscountAmount","payment_method":"PaymentMethod","status":"OrderStatus",
    }
    existing=set(df.columns)
    rename={}
    for column in df.columns:
        normalized=str(column).strip().casefold()
        target=aliases.get(normalized)
        if target and target not in existing:
            rename[column]=target
            existing.add(target)
    return df.rename(columns=rename)

def load_sample() -> pd.DataFrame:
    rng=np.random.default_rng(27)
    products=["Canvas Tote","Ceramic Mug","Desk Lamp","Notebook Set","Travel Bottle","Wool Throw","Tea Sampler","Phone Stand"]
    rows=[]
    start=pd.Timestamp("2024-01-01")
    for customer in range(1,241):
        tier=rng.choice(["regular","high","occasional"],p=[.55,.18,.27])
        count=int(rng.integers(5,19) if tier=="regular" else rng.integers(12,31) if tier=="high" else rng.integers(1,6))
        favorite=int(rng.integers(len(products)))
        for _ in range(count):
            prod=products[favorite if rng.random()<.32 else int(rng.integers(len(products)))]
            qty=int(rng.integers(1,4) if tier!="high" else rng.integers(1,6))
            price=round(float(rng.choice([12.0,18.0,24.0,32.0,45.0,68.0]))*rng.uniform(.88,1.12),2)
            when=start+pd.Timedelta(days=int(rng.integers(0,690)))
            rows.append((customer,prod,qty,price,when.date(),str(rng.choice(["France","Germany","United Kingdom","Spain","Netherlands"])),int(rng.integers(20,71)),str(rng.choice(["F","M","Other"],p=[.48,.48,.04]))))
    return pd.DataFrame(rows,columns=["CustomerID","Product","Quantity","UnitPrice","InvoiceDate","Country","Age","Gender"])


def dunnhumby_files_available(data_dir=None) -> bool:
    root=Path(data_dir) if data_dir else Path(__file__).resolve().parents[1]/"data"/"raw"
    return (root/"transaction_data.csv").is_file() and (root/"product.csv").is_file()


def load_dunnhumby_sample(data_dir=None, sample_size=MAX_UPLOAD_ROWS) -> pd.DataFrame:
    """Load a reproducible, time-spanning sample of real Dunnhumby grocery lines."""
    root=Path(data_dir) if data_dir else Path(__file__).resolve().parents[1]/"data"/"raw"
    transaction_path=root/"transaction_data.csv"
    product_path=root/"product.csv"
    if not transaction_path.is_file() or not product_path.is_file():
        raise FileNotFoundError("Place transaction_data.csv and product.csv in data/raw to load Dunnhumby.")

    product_columns=["PRODUCT_ID","DEPARTMENT","COMMODITY_DESC","SUB_COMMODITY_DESC","CURR_SIZE_OF_PRODUCT"]
    products=pd.read_csv(product_path,usecols=product_columns,dtype={"PRODUCT_ID":"string"})
    products["PRODUCT_ID"]=products["PRODUCT_ID"].astype("string").str.strip()
    products["DEPARTMENT"]=products["DEPARTMENT"].astype("string").str.strip().str.upper()
    products=products[products["DEPARTMENT"].isin(DUNNHUMBY_FOOD_DEPARTMENTS)].copy()
    products=products.drop_duplicates("PRODUCT_ID",keep="first")
    food_product_ids=set(products["PRODUCT_ID"].dropna().astype(str))

    transaction_columns=["household_key","BASKET_ID","DAY","PRODUCT_ID","QUANTITY","SALES_VALUE"]
    chunks=[]
    fraction=min(1.0,(max(1,int(sample_size))*1.5)/DUNNHUMBY_ROWS)
    for chunk_number,chunk in enumerate(pd.read_csv(
        transaction_path,
        usecols=transaction_columns,
        dtype={"household_key":"string","BASKET_ID":"string","PRODUCT_ID":"string"},
        chunksize=200_000,
    )):
        chunk["QUANTITY"]=pd.to_numeric(chunk["QUANTITY"],errors="coerce")
        chunk["SALES_VALUE"]=pd.to_numeric(chunk["SALES_VALUE"],errors="coerce")
        chunk["DAY"]=pd.to_numeric(chunk["DAY"],errors="coerce")
        chunk=chunk.dropna(subset=["household_key","BASKET_ID","DAY","PRODUCT_ID","QUANTITY","SALES_VALUE"])
        chunk=chunk[(chunk["QUANTITY"]>0)&(chunk["SALES_VALUE"]>=0)]
        chunk=chunk[chunk["PRODUCT_ID"].astype(str).isin(food_product_ids)]
        take=min(len(chunk),max(1,int(round(len(chunk)*fraction))))
        if take:
            chunks.append(chunk.sample(n=take,random_state=27+chunk_number))
    if not chunks:
        raise ValueError("Aucune ligne d’achat valide n’a été trouvée dans transaction_data.csv.")

    transactions=pd.concat(chunks,ignore_index=True)
    if len(transactions)>sample_size:
        transactions=transactions.sample(n=sample_size,random_state=27)
    transactions=transactions.merge(products,on="PRODUCT_ID",how="left",validate="many_to_one")
    transaction_labels=transactions["SUB_COMMODITY_DESC"].fillna(transactions["COMMODITY_DESC"]).fillna("Grocery item")
    sizes=transactions["CURR_SIZE_OF_PRODUCT"].fillna("").astype(str).str.strip()
    transactions["Product"]=transaction_labels.astype(str).str.strip()+" · #"+transactions["PRODUCT_ID"].astype(str)
    has_size=sizes.ne("")
    transactions.loc[has_size,"Product"] += " ("+sizes.loc[has_size]+")"
    transactions["CustomerID"]=transactions["household_key"].astype(str)
    transactions["InvoiceID"]=transactions["BASKET_ID"].astype(str)
    transactions["Quantity"]=transactions["QUANTITY"]
    transactions["UnitPrice"]=transactions["SALES_VALUE"]/transactions["QUANTITY"]
    transactions["RelativeDay"]=transactions["DAY"].astype(int)
    transactions["InvoiceDate"]=pd.Timestamp("2000-01-01")+pd.to_timedelta(transactions["RelativeDay"]-1,unit="D")
    transactions["Category"]=transactions["DEPARTMENT"].fillna("Unclassified").astype(str).str.strip().str.title()
    transactions["SubCategory"]=transactions["COMMODITY_DESC"].fillna("Unclassified").astype(str).str.strip().str.title()
    result=transactions[["CustomerID","Product","Quantity","UnitPrice","InvoiceDate","InvoiceID","Category","SubCategory","RelativeDay"]].copy()
    result["Quantity"]=pd.to_numeric(result["Quantity"],errors="coerce")
    result["UnitPrice"]=pd.to_numeric(result["UnitPrice"],errors="coerce")
    result=result.dropna(subset=["CustomerID","Product","Quantity","UnitPrice","InvoiceDate"])
    result=result[(result["Quantity"]>0)&(result["UnitPrice"]>=0)]
    return result.reset_index(drop=True)

def read_upload(upload) -> pd.DataFrame:
    if upload is None: return load_sample()
    if getattr(upload,"size",0)>20*1024*1024:
        raise ValueError("Fichier trop volumineux pour l’analyse interactive. Utilisez un extrait nettoyé de 20 000 lignes maximum, comme le fichier d’exemple préparé.")
    name=upload.name.lower()
    if name.endswith(".csv"): df=pd.read_csv(upload)
    elif name.endswith(".xlsx"): df=pd.read_excel(upload)
    else: raise ValueError("Importez un fichier CSV ou Excel.")
    df.columns=[str(c).strip() for c in df.columns]
    df=normalize_upload_columns(df)
    if "UnitPrice" not in df and "Quantity" in df:
        sales_column=next((column for column in df.columns if str(column).strip().casefold()=="sales"),None)
        if sales_column:
            sales=pd.to_numeric(df[sales_column],errors="coerce")
            quantity=pd.to_numeric(df["Quantity"],errors="coerce").replace(0,np.nan)
            df["UnitPrice"]=sales/quantity
    missing=REQUIRED-set(df.columns)
    if missing: raise ValueError("Colonnes obligatoires manquantes : "+", ".join(sorted(missing)))
    df=df.replace({chr(92)+"N":pd.NA,"":pd.NA})
    if "OrderStatus" in df:
        status=df.OrderStatus.astype("string").str.strip().str.casefold()
        df=df.loc[~status.isin(["canceled","cancelled","refund","refunded","order_refunded","fraud","exchange","pending","pending_paypal","processing","holded","payment_review"])].copy()
    df=df.dropna(subset=["CustomerID","Product","Quantity","UnitPrice","InvoiceDate"]).copy()
    df["Quantity"]=pd.to_numeric(df["Quantity"],errors="coerce")
    df["UnitPrice"]=pd.to_numeric(df["UnitPrice"],errors="coerce")
    df["InvoiceDate"]=pd.to_datetime(df["InvoiceDate"],errors="coerce")
    if "DiscountAmount" in df:
        df["DiscountAmount"]=pd.to_numeric(df["DiscountAmount"],errors="coerce").fillna(0)
    df=df.dropna(subset=["Quantity","UnitPrice","InvoiceDate"])
    df=df[(df.Quantity>0)&(df.UnitPrice>=0)]
    if "DiscountAmount" in df:
        df=df[df.DiscountAmount.between(0,df.Quantity*df.UnitPrice)]
    if df.empty: raise ValueError("Aucune ligne de vente valide ne reste après le nettoyage.")
    if len(df)>MAX_UPLOAD_ROWS:
        raise ValueError(f"Le fichier contient {len(df):,} lignes valides. Pour garder l’analyse réactive, préparez un extrait de {MAX_UPLOAD_ROWS:,} lignes maximum.")
    return df
