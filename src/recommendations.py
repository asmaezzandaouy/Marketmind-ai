import pandas as pd
import re
from unicodedata import combining, normalize
from src.analytics import usable

def recommend(df,customer,limit=5):
    x=usable(df)
    bought=set(x.loc[x.CustomerID==customer,"Product"].astype(str))
    aggregations=dict(Units=("Quantity","sum"),Customers=("CustomerID","nunique"),Revenue=("Revenue","sum"))
    if "Category" in x:
        aggregations["Category"]=("Category",lambda values: values.dropna().astype(str).mode().iloc[0] if not values.dropna().empty else "")
    popularity=x.groupby("Product").agg(**aggregations)
    purchased=x[x.CustomerID==customer]
    if not purchased.empty:
        affinities=purchased.Product.value_counts(normalize=True)
        peer_ids=x[x.Product.isin(affinities.index)].groupby("CustomerID").filter(lambda g: g.CustomerID.nunique()==1)
        peers=set(x[x.Product.isin(affinities.index)].CustomerID.unique())-{customer}
        peer_counts=x[x.CustomerID.isin(peers)&~x.Product.isin(bought)].groupby("Product").CustomerID.nunique()
        popularity["Affinity"]=peer_counts
        reason="Souvent acheté par des clients aux achats similaires"
    else: reason="Produit populaire dans les données chargées"
    pool=popularity[~popularity.index.astype(str).isin(bought)].sort_values(["Affinity","Units","Revenue"],ascending=False) if "Affinity" in popularity else popularity[~popularity.index.astype(str).isin(bought)].sort_values(["Units","Revenue"],ascending=False)
    return [{"Product":p,"Category":str(r.Category) if "Category" in r.index else "","Reason":reason,"Customers":int(r.Customers),"Units sold":int(r.Units)} for p,r in pool.head(limit).iterrows()]


NEED_TERMS = {
    "travel": ["travel", "voyage", "voyager", "bottle", "tote"],
    "work": ["desk", "notebook", "lamp", "office", "bureau", "study", "travail", "stand"],
    "drink": ["tea", "boisson", "boire", "the", "cafe", "drink", "beverage", "coffee", "juice"],
    "drinkware": ["mug", "bottle", "gourde", "bouteille", "tasse", "cup", "thermos"],
    "home": ["throw", "lamp", "mug", "home", "maison", "salon", "deco", "decoration", "furniture", "meuble", "mobilier", "chaise", "chair", "table"],
    "food": ["food", "alimentaire", "aliment", "nourriture", "manger", "grocery", "groceries", "course", "courses", "epicerie", "milk", "lait", "bread", "pain", "apple", "pomme", "banana", "banane", "potato", "pomme de terre", "tomato", "tomate", "vegetable", "legume", "fruit", "chicken", "poulet", "beef", "boeuf", "fish", "poisson", "cheese", "fromage", "yogurt", "yaourt", "cereal", "cereale", "pasta", "pates", "coffee", "cafe", "tea", "the", "juice", "jus", "snack"],
}

NEED_PRODUCT_TERMS = {
    "travel": ["travel", "bottle", "tote"],
    "work": ["desk", "notebook", "lamp", "office", "bureau", "study", "stand"],
    "drink": ["tea", "beverage", "drink", "coffee", "juice"],
    "drinkware": ["mug", "bottle", "cup", "thermos"],
    "home": ["throw", "lamp", "mug", "home", "maison", "salon", "deco", "decoration", "chair", "table", "desk", "bookcase", "sofa", "furnishing"],
    "food": ["milk", "lait", "bread", "pain", "apple", "pomme", "banana", "banane", "potato", "tomato", "vegetable", "legume", "fruit", "chicken", "poulet", "beef", "boeuf", "fish", "poisson", "cheese", "fromage", "yogurt", "yaourt", "cereal", "pasta", "coffee", "cafe", "tea", "juice", "snack", "grocery", "food"],
}

CATEGORY_NEEDS = {
    "technology": {
        "terms": ["tech", "technology", "technologie", "electronics", "electronique", "mobile", "telephone", "smartphone", "tablette", "ordinateur", "computer"],
        "categories": ["mobiles & tablets", "computing", "entertainment", "technology"],
        "product_terms": ["iphone", "samsung", "mobile", "phone", "tablet", "laptop", "computer", "huawei", "oppo", "vivo"],
    },
    "beauty": {
        "terms": ["beauty", "beaute", "maquillage", "makeup", "cosmetique", "cosmetics", "skincare", "soin"],
        "categories": ["beauty & grooming"],
        "product_terms": ["makeup", "cosmetic", "lipstick", "perfume", "beauty", "cream", "skincare", "body spray"],
    },
    "baby": {
        "terms": ["baby", "bebe", "enfant", "enfants", "kids"],
        "categories": ["kids & baby"],
        "product_terms": ["baby", "kid", "child", "infant", "diaper", "toy"],
    },
    "food": {
        "terms": ["food", "alimentaire", "aliment", "nourriture", "manger", "boire", "boisson", "grocery", "groceries", "course", "courses", "epicerie"],
        "categories": ["grocery", "produce", "meat", "dairy", "deli", "frozen grocery", "bakery", "seafood", "pastry", "nutrition", "soghaat", "superstore"],
        "product_terms": ["sweet", "food", "grocery", "rice", "milk", "tea", "bread", "apple", "banana", "potato", "tomato", "vegetable", "fruit", "chicken", "beef", "fish", "cheese", "yogurt", "cereal", "pasta", "coffee", "juice", "snack"],
    },
    "fashion": {
        "terms": ["fashion", "mode", "vetement", "vetements", "clothes", "clothing"],
        "categories": ["men's fashion", "women's fashion"],
        "product_terms": ["shirt", "dress", "trouser", "shoe", "clothing", "fashion", "abaya"],
    },
    "home": {
        "terms": ["home", "maison", "electromenager", "appliance", "appliances", "furniture", "meuble", "mobilier", "chaise", "chair", "table"],
        "categories": ["home & living", "appliances", "furniture"],
        "product_terms": ["appliance", "home", "living", "kitchen", "refrigerator", "vacuum", "fan", "chair", "table", "desk", "bookcase", "sofa", "furnishing"],
    },
    "health": {
        "terms": ["health", "sante", "pharmacy", "pharmacie", "parapharmacie", "medical", "medicine"],
        "categories": ["health & sports"],
        "product_terms": ["medicine", "medical", "health", "vitamin", "pharmacy", "pharma"],
    },
    "work": {
        "terms": ["office", "bureau", "school", "ecole", "education", "travail", "work"],
        "categories": ["school & education", "computing", "office supplies"],
        "product_terms": ["laptop", "office", "office supplies", "school", "book", "education", "computer", "binder", "paper", "label", "storage", "art"],
    },
}

def _plain_text(value):
    text = normalize("NFD", str(value).casefold())
    return "".join(char for char in text if not combining(char))


def _has_term(text, term):
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None


def recommend_by_preferences(df, question, budget=None, criterion="popular", limit=3):
    """Suggest catalog items using names and observed transaction price/popularity."""
    if df.empty or not {"Product", "Quantity", "UnitPrice"}.issubset(df.columns):
        return {"items": [], "need_matched": False, "category_matched": False, "budget_matched": False, "needs": []}
    x=df.copy()
    x["Quantity"]=pd.to_numeric(x["Quantity"],errors="coerce")
    x["UnitPrice"]=pd.to_numeric(x["UnitPrice"],errors="coerce")
    x=x.dropna(subset=["Product","Quantity","UnitPrice"])
    if x.empty:
        return {"items": [], "need_matched": False, "category_matched": False, "budget_matched": False, "needs": []}
    if "CustomerID" not in x:
        x["CustomerID"]="unknown"
    gross=x.Quantity*x.UnitPrice
    if "DiscountAmount" in x:
        discount=pd.to_numeric(x["DiscountAmount"],errors="coerce").fillna(0)
        x["Revenue"]=gross-discount
        x["ObservedUnitPrice"]=(x.UnitPrice-discount/x.Quantity).clip(lower=0)
    else:
        x["Revenue"]=gross
        x["ObservedUnitPrice"]=x.UnitPrice
    aggregations=dict(
        Units=("Quantity","sum"),
        Customers=("CustomerID","nunique"),
        Revenue=("Revenue","sum"),
    )
    aggregations["AvgPrice"]=("ObservedUnitPrice","mean")
    if "Category" in x:
        aggregations["Category"]=("Category",lambda values: values.dropna().astype(str).mode().iloc[0] if not values.dropna().empty else "")
    catalog=x.groupby("Product",as_index=False).agg(**aggregations)
    q=" ".join(_plain_text(question).split())
    product_needs=[need for need,terms in NEED_TERMS.items() if any(_has_term(q, term) for term in terms)]
    category_needs=[need for need,info in CATEGORY_NEEDS.items() if any(_has_term(q,_plain_text(term)) for term in info["terms"])]
    needs=list(dict.fromkeys(product_needs+category_needs))
    need_terms=[term for need in product_needs for term in NEED_PRODUCT_TERMS[need]]
    need_terms.extend(term for need in category_needs for term in CATEGORY_NEEDS[need]["product_terms"])
    category_terms=[term for need in category_needs for term in CATEGORY_NEEDS[need]["categories"]]
    if "Category" in catalog:
        normalized_categories=catalog.Category.astype(str).apply(_plain_text)
        direct_categories=[cat for cat in normalized_categories.unique() if cat and cat in q]
        category_terms=list(dict.fromkeys(category_terms+direct_categories))
        category_mask=normalized_categories.apply(lambda value:any(term in value for term in category_terms)) if category_terms else pd.Series(False,index=catalog.index)
    else:
        category_mask=pd.Series(False,index=catalog.index)
    product_mask=catalog.Product.astype(str).apply(_plain_text).apply(lambda name:any(_has_term(name, term) for term in need_terms)) if need_terms else pd.Series(False,index=catalog.index)
    matched=catalog[category_mask|product_mask] if category_terms or need_terms else catalog
    need_matched=not matched.empty
    # If the user stated a need, don't return unrelated popular items when no
    # product name in the loaded catalog supports that need.
    if needs and not need_matched:
        return {"items": [], "need_matched": False, "category_matched": False, "budget_matched": False, "needs": needs}
    pool=matched if need_matched else catalog
    if budget is not None:
        pool=pool[pool.AvgPrice<=budget]
    budget_matched=not pool.empty
    if criterion=="cheapest":
        pool=pool.sort_values(["AvgPrice","Units","Customers"],ascending=[True,False,False])
    elif criterion=="revenue":
        pool=pool.sort_values(["Revenue","Customers"],ascending=False)
    else:
        pool=pool.sort_values(["Units","Customers","Revenue"],ascending=False)
    items=[]
    for _,row in pool.head(limit).iterrows():
        basis="Catégorie correspondante" if "Category" in row and category_terms else "Nom du produit correspondant au besoin indiqué" if need_matched else "Produit le plus vendu dans les données"
        item={
            "Product":str(row.Product),
            "AvgPrice":round(float(row.AvgPrice),2),
            "Units":int(row.Units),
            "Customers":int(row.Customers),
            "Revenue":round(float(row.Revenue),2),
            "Reason":basis,
        }
        if "Category" in row:
            item["Category"]=str(row.Category)
        items.append(item)
    return {"items":items,"need_matched":need_matched,"category_matched":bool(category_terms and "Category" in catalog and category_mask.any()),"budget_matched":budget_matched,"needs":needs}
