from __future__ import annotations

import streamlit as st
import plotly.express as px
import pandas as pd

from src.analytics import overview, monthly_sales, product_summary, category_summary
from src.api_client import ask_assistant
from src.data import load_sample, read_upload
from src.recommendations import recommend
from src.segmentation import segment_customers


st.set_page_config(page_title="MarketMind AI", page_icon="✦", layout="wide")
theme = st.session_state.get("appearance", "SaaS clair")
dark_mode = theme == "Nuit analytique"
if dark_mode:
    bg, surface, text, muted, border = "#111c28", "#182533", "#e4edf3", "#a9bac8", "#293a49"
    accent, secondary = "#65d4bf", "#e5a64b"
else:
    bg, surface, text, muted, border = "#f4f7f9", "#ffffff", "#182c3b", "#657787", "#e2e9ed"
    accent, secondary = "#168c7c", "#d28a4c"
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{{--mm-bg:{bg};--mm-surface:{surface};--mm-text:{text};--mm-muted:{muted};--mm-border:{border};--mm-accent:{accent};--mm-secondary:{secondary}}}
html,body,[class*=\"css\"]{{font-family:'DM Sans',sans-serif}}
h1,h2,h3{{font-family:Manrope,sans-serif;color:var(--mm-text)}}
.stApp{{background:var(--mm-bg);color:var(--mm-text)}}
[data-testid=\"stHeader\"]{{background:transparent}}
[data-testid=\"stSidebar\"]{{background:#102b3d;border-right:1px solid rgba(255,255,255,.08)}}
[data-testid=\"stSidebar\"] *{{color:#edf6f7}}
[data-testid=\"stSidebar\"] [data-testid=\"stFileUploader\"]{{background:rgba(255,255,255,.06);border-radius:12px;padding:8px}}
[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] [role=\"radiogroup\"]{{gap:.28rem}}
[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] label{{padding:.55rem .65rem;border-radius:9px;transition:background .15s ease;font-size:.91rem}}
[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] label:hover{{background:rgba(255,255,255,.08)}}
[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] label:has(input:checked){{background:#1d4354;font-weight:650}}
[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] input[type=\"radio\"]{{display:none}}
[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] label p{{margin:0}}
.block-container{{padding-top:1.6rem;max-width:1440px}}
.page-header{{margin:0 0 1.25rem;padding:0 0 1rem;border-bottom:1px solid var(--mm-border)}}
.eyebrow{{font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:var(--mm-muted);margin-bottom:.35rem}}
.page-header h1{{font-size:1.65rem;margin:0 0 .3rem;color:var(--mm-text)}}
.page-header p{{color:var(--mm-muted);margin:0;font-size:.95rem}}
[data-testid=\"stMetric\"]{{background:var(--mm-surface);border:1px solid var(--mm-border);padding:14px 16px;border-radius:13px;box-shadow:0 4px 14px rgba(10,30,45,.035)}}
[data-testid=\"stMetricLabel\"]{{color:var(--mm-muted)}}
[data-testid=\"stMetricValue\"]{{color:var(--mm-text)}}
[data-testid=\"stVerticalBlockBorderWrapper\"]{{border-color:var(--mm-border);border-radius:13px}}
[data-testid=\"stDataFrame\"], [data-testid=\"stPlotlyChart\"]{{background:var(--mm-surface);border-radius:12px}}
[data-testid=\"stAlert\"]{{border-radius:11px}}
[data-testid=\"stChatMessage\"]{{background:var(--mm-surface);border:1px solid var(--mm-border);border-radius:13px}}
small,.stCaption{{color:var(--mm-muted)}}
[data-testid="stRadio"] label{{font-weight:550}}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{{gap:.55rem}}
[data-testid="stSidebar"] [data-testid="stExpander"]{{border:1px solid rgba(255,255,255,.18);border-radius:9px}}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{{background:rgba(255,255,255,.05)}}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] *{{color:#edf6f7!important}}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] svg{{color:#edf6f7!important;stroke:#edf6f7!important}}
[data-testid="stSidebar"] [data-testid="stAlert"]{{background:#183a4b;border:1px solid rgba(255,255,255,.14)}}
[data-testid="stSidebar"] [data-testid="stAlert"] *{{color:#edf6f7!important}}
[data-testid="stSidebar"] [data-testid="stExpander"] svg{{color:#edf6f7!important;stroke:#edf6f7!important}}
[data-testid="stSidebar"] [data-testid="stExpander"] details>summary{{background:#102b3d!important;color:#edf6f7!important;border-radius:9px}}
[data-testid="stSidebar"] [data-testid="stExpander"] details>summary *{{background:transparent!important;color:#edf6f7!important}}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{{background:#183a4b!important;border:1px dashed #91a9b6!important}}
[data-testid="stSidebar"] [data-testid="stFileUploader"] button{{background:#1d5264!important;border:1px solid #91a9b6!important;color:#fff!important}}
[data-testid="stSidebar"] [data-testid="stFileUploader"] button *{{color:#fff!important;fill:#fff!important;stroke:#fff!important}}
[data-testid="stSidebar"] [data-testid="stAlert"]{{background:#183a4b!important;border:1px solid #385b6a!important;color:#edf6f7!important}}
[data-testid="stSidebar"] [data-testid="stAlert"]>div{{background:transparent!important}}
[data-testid="stSidebar"] [data-testid="stAlert"] p{{color:#edf6f7!important}}
.mm-brand{{display:flex;align-items:center;gap:10px;color:#f5f8fa;font-size:1.18rem;font-weight:750;letter-spacing:-.03em;margin:.35rem 0 2.1rem}}
.mm-brand svg{{width:21px;height:21px;fill:none;stroke:#dbeaf0;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}}
.mm-nav-label{{color:#90a5b1;font-size:.67rem;letter-spacing:.14em;margin:0 0 .55rem .55rem}}
.mm-profile{{display:flex;align-items:center;gap:11px;border-top:1px solid rgba(255,255,255,.32);padding:1.15rem .35rem .25rem;margin-top:1.2rem;color:#f5f8fa}}
.mm-avatar{{width:29px;height:29px;border-radius:50%;background:#193c4c;display:grid;place-items:center;font-size:.68rem;font-weight:700}}
.mm-profile strong,.mm-profile span{{display:block;font-size:.75rem}}.mm-profile span{{color:#a7b7c1;margin-top:3px}}
[data-testid="stFileUploaderDropzone"]{{background:rgba(255,255,255,.04)}}
</style>""", unsafe_allow_html=True)

if dark_mode:
    st.markdown("""<style>
    [data-testid="stBottom"], [data-testid="stBottomBlockContainer"], [data-testid="stChatInput"]{background:#111c28!important}
    [data-testid="stBottomBlockContainer"]{border-top:1px solid #293a49!important}
    [data-testid="stChatInput"]>div{background:#182533!important;border:1px solid #435565!important;border-radius:12px!important}
    [data-testid="stChatInput"] textarea{background:#182533!important;color:#e4edf3!important;-webkit-text-fill-color:#e4edf3!important}
    [data-testid="stChatInput"] textarea::placeholder{color:#a9bac8!important;-webkit-text-fill-color:#a9bac8!important;opacity:1}
    [data-testid="stChatInput"] button{background:#1d4354!important;color:#fff!important;border-radius:8px!important}
    [data-testid="stChatInput"] button svg{fill:none!important;stroke:#fff!important}
    [data-testid="stButton"] button{background:#1d4354!important;color:#f3f7fa!important;border:1px solid #496271!important}
    [data-testid="stButton"] button:hover{background:#28566a!important;color:#fff!important}
    [data-testid="stRadio"] label{color:#e4edf3!important}
    [data-testid="stRadio"] input{accent-color:#65d4bf!important}
    [data-testid="stChatMessage"]{background:#182533!important;color:#e4edf3!important;border-color:#293a49!important}
    </style>""", unsafe_allow_html=True)

@st.cache_data
def empty_data():
    return load_sample().iloc[0:0].copy()

def show_chart(fig):
    fig.update_layout(
        template="plotly_dark" if dark_mode else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color=text,
        margin=dict(l=12, r=12, t=24, b=12),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor=border, zerolinecolor=border)
    fig.update_yaxes(gridcolor=border, zerolinecolor=border)
    st.plotly_chart(fig, use_container_width=True)

with st.sidebar:
    st.markdown("""<div class="mm-brand"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v4M12 17v4M3 12h4m10 0h4M5.6 5.6l2.8 2.8m7.2 7.2 2.8 2.8m0-12.8-2.8 2.8m-7.2 7.2-2.8 2.8"/><path d="M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7Z"/></svg><span>MarketMind</span></div>""", unsafe_allow_html=True)
    st.markdown("<div class='mm-nav-label'>ESPACE DE TRAVAIL</div>", unsafe_allow_html=True)
    entries = [
        ("overview", "Vue d\u2019ensemble", "\u2302"),
        ("customers", "Analyse clients", "\U0001f465"),
        ("segments", "Segments clients", "\u25c9"),
        ("products", "Recommandations produits", "\u25a3"),
        ("assistant", "Assistant IA", "\U0001f4ac"),
    ]
    if st.session_state.get("page_navigation") in {"forecast", "marketing"}:
        st.session_state["page_navigation"]="overview"
    page = st.radio(
        "Navigation",
        [item[0] for item in entries],
        format_func=lambda key: f"{next(item[2] for item in entries if item[0] == key)}  {next(item[1] for item in entries if item[0] == key)}",
        key="page_navigation",
        label_visibility="collapsed",
    )
    with st.expander("Importer des donn\u00e9es"):
        if "upload_version" not in st.session_state:
            st.session_state["upload_version"] = 0
        upload_key = f"transaction_upload_{st.session_state['upload_version']}"
        uploaded = st.file_uploader("Choisir un fichier CSV ou Excel", type=["csv", "xlsx"], key=upload_key)
        if uploaded:
            try:
                imported = read_upload(uploaded)
                st.session_state["loaded_transactions"] = imported
                st.session_state["loaded_filename"] = uploaded.name
                st.success("Fichier import\u00e9")
            except Exception as exc:
                st.error(f"Impossible de lire ce fichier : {exc}")
        elif "loaded_transactions" in st.session_state:
            st.success(f"Donn\u00e9es pr\u00eates : {st.session_state.get('loaded_filename', 'fichier import\u00e9')}")
        else:
            st.info("Aucun fichier import\u00e9.")
        if "loaded_transactions" in st.session_state and st.button("Effacer les donn\u00e9es", key="clear_loaded_data"):
            st.session_state.pop("loaded_transactions", None)
            st.session_state.pop("loaded_filename", None)
            st.session_state["upload_version"] += 1
            st.rerun()
    st.markdown("""<div class="mm-profile"><div class="mm-avatar">MM</div><div><strong>Mon espace</strong><span>Plan essentiel</span></div></div>""", unsafe_allow_html=True)


with st.container():
    top_left, top_theme = st.columns([7, 3], vertical_alignment="center")
    with top_left:
        st.caption("MARKETMIND AI | INTELLIGENCE MARKETING")
        if "loaded_filename" in st.session_state:
            st.caption(f"Fichier charg\u00e9 : {st.session_state['loaded_filename']}")
    with top_theme:
        st.radio("Apparence", ["SaaS clair", "Nuit analytique"], key="appearance", label_visibility="collapsed", horizontal=True)

if "loaded_transactions" in st.session_state:
    df = st.session_state["loaded_transactions"]
else:
    df = empty_data()

metrics = overview(df)
page_titles = {
    "overview": ("TABLEAU DE BORD · SYNTHÈSE", "Bonjour, bienvenue", "Voici les résultats de votre activité."),
    "customers": ("EXPLORATION · CLIENTS", "Comprendre vos clients", "Explorez les achats et les caractéristiques disponibles."),
    "segments": ("ANALYSE · SEGMENTS", "Vos groupes de clients", "Des groupes fondés sur les comportements d’achat observés."),
    "products": ("DÉCOUVERTE · PRODUITS", "Des produits à recommander", "Des suggestions calculées à partir des achats observés."),
    "assistant": ("ASSISTANT · ANALYSE", "Posez vos questions", "L’assistant s’appuie sur les données actuellement chargées."),
}
eyebrow, title, subtitle = page_titles.get(page, page_titles["overview"])
st.markdown(f'<div class="page-header"><div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

loaded_filename=st.session_state.get("loaded_filename", "").casefold()
if loaded_filename == "marketmind_online_retail_ii_sample.csv":
    st.info("Vous utilisez un extrait de 17 530 lignes du dataset Online Retail II. Les indicateurs et tendances décrivent cet extrait, pas l’ensemble des ventes d’origine. Les prix sont en livres sterling (£) et le fichier source ne contient pas de catégories produits.")
elif loaded_filename == "marketmind_sample.csv":
    st.info("Cet échantillon est synthétique : il sert à essayer l’application et ne décrit pas des ventes réelles.")
elif loaded_filename == "marketmind_superstore_sample.csv":
    st.info("Jeu Sample Superstore : 9 994 lignes de ventes, 3 catégories et 17 sous-catégories. La devise est supposée être le dollar américain ($), car elle n’est pas précisée dans le fichier. Le prix unitaire est calculé avec Sales ÷ Quantity.")
elif loaded_filename in {"dunnhumby · échantillon réel", "marketmind_dunnhumby_food_sample.csv"}:
    st.info("Échantillon de 20 000 achats réels dans les rayons alimentaires, tirés des 2,6 millions de lignes Dunnhumby. Les indicateurs décrivent cet échantillon, pas le jeu complet. Les catégories sont en anglais; les produits sont décrits par leur sous-catégorie et leur code, sans nom de marque. Le montant par unité est calculé à partir de SALES_VALUE ÷ QUANTITY. Les jours sont relatifs, sans dates calendrier réelles.")

if page == "overview":
    cols=st.columns(4)
    for col,(label,value) in zip(cols,[("Clients",f"{metrics['customers']:,}"),("Produits",f"{metrics['products']:,}"),("Chiffre d’affaires · unité du fichier",f"{metrics['revenue']:,.0f}"),("Panier moyen estimé · unité du fichier",f"{metrics['aov']:,.2f}")]): col.metric(label,value)
    left,right=st.columns([1.5,1])
    sales=monthly_sales(df)
    with left:
        relative_period="RelativeDay" in df
        st.markdown("### Évolution des ventes · périodes relatives" if relative_period else "### Évolution du chiffre d’affaires")
        if len(sales): show_chart(px.line(sales,x="Month",y="Revenue",markers=True,labels={"Month":"Période relative (30 jours)" if relative_period else "Mois","Revenue":"Ventes observées" if relative_period else "Chiffre d’affaires"},color_discrete_sequence=[accent]))
        elif metrics["customers"] == 0: st.caption("Importez des données pour voir l’évolution mensuelle.")
        else: st.info("Ajoutez des dates de transaction valides pour afficher la tendance.")
    with right:
        st.markdown("### Produits au chiffre d’affaires le plus élevé")
        products=product_summary(df).head(8)
        if len(products): show_chart(px.bar(products.sort_values("Revenue"),x="Revenue",y="Product",orientation="h",color_discrete_sequence=[secondary]))
        else: st.caption("Importez des données pour voir les ventes par produit.")
    st.markdown("### À retenir")
    st.info(metrics["insight"])
elif page == "customers":
    st.caption(f"{len(df):,} lignes de transaction · {metrics['customers']:,} clients uniques")
    if df.empty:
        st.info("Aucune donnée chargée. Importez un fichier CSV ou Excel pour commencer l’analyse.")
    else:
        customer_view=df.drop(columns=["InvoiceDate"],errors="ignore").rename(columns={"RelativeDay":"Jour relatif"}) if "RelativeDay" in df else df
        st.dataframe(customer_view.head(1000),use_container_width=True,hide_index=True)
        a,b=st.columns(2)
        with a:
            if "Country" in df: show_chart(px.histogram(df,x="Country",title="Transactions par pays",labels={"Country":"Pays"},color_discrete_sequence=[accent]))
        with b:
            if "Quantity" in df: show_chart(px.histogram(df,x="Quantity",title="Répartition des quantités achetées",labels={"Quantity":"Quantité"},color_discrete_sequence=[secondary]))
        st.download_button("Télécharger les données nettoyées",df.to_csv(index=False).encode(),"marketmind_donnees_nettoyees.csv","text/csv")
elif page == "segments":
    clustered,profile,score=segment_customers(df)
    if profile.empty: st.warning("L’historique d’achat est insuffisant pour créer des segments clients.")
    else:
        st.caption(f"Segmentation K-Means · score de silhouette {score:.2f} (un score élevé indique généralement des groupes mieux séparés)")
        profile_display=profile.rename(columns={"Segment":"Segment","Customers":"Clients","Orders":"Commandes moyennes","Revenue":"Chiffre d’affaires moyen","Units":"Articles moyens","Avg order value":"Panier moyen"})
        st.dataframe(profile_display,use_container_width=True,hide_index=True)
        show_chart(px.scatter(profile,x="Orders",y="Revenue",size="Customers",color="Segment",hover_data=["Avg order value"],labels={"Orders":"Commandes moyennes par client","Revenue":"Chiffre d’affaires moyen par client","Customers":"Clients","Segment":"Segment","Avg order value":"Panier moyen"}))
        st.download_button("Télécharger les segments clients",clustered.to_csv(index=False).encode(),"marketmind_segments.csv","text/csv")
elif page == "products":
    if df.empty:
        st.info("Aucune donnée chargée. Importez un fichier pour filtrer les produits et afficher les recommandations.")
    else:
        source=df.copy()
        source["Quantity"]=pd.to_numeric(source["Quantity"],errors="coerce")
        source["UnitPrice"]=pd.to_numeric(source["UnitPrice"],errors="coerce")
        source=source.dropna(subset=["Product","Quantity","UnitPrice"])
        source["ObservedUnitPrice"]=source["UnitPrice"]
        if "DiscountAmount" in source:
            discount=pd.to_numeric(source["DiscountAmount"],errors="coerce").fillna(0)
            safe_quantity=source["Quantity"].replace(0,pd.NA)
            source["ObservedUnitPrice"]=(source["UnitPrice"]-discount/safe_quantity).clip(lower=0).fillna(source["UnitPrice"])
            source["Revenue"]=source["Quantity"]*source["UnitPrice"]-discount
        else:
            source["Revenue"]=source["Quantity"]*source["UnitPrice"]
        product_groups=source.groupby("Product",as_index=False)
        catalog=product_groups.agg(
            Units=("Quantity","sum"), Revenue=("Revenue","sum"),
            Customers=("CustomerID","nunique"), AvgPrice=("ObservedUnitPrice","mean"),
        )
        catalog["AvgPrice"]=catalog["AvgPrice"].round(2)
        if "Category" in source:
            product_categories=source.groupby("Product")["Category"].agg(lambda values: values.dropna().astype(str).mode().iloc[0] if not values.dropna().empty else "")
            catalog=catalog.merge(product_categories.rename("Category"),on="Product",how="left")

        st.markdown("#### Filtres des recommandations")
        with st.container(border=True):
            filter_cols=st.columns([1.15,1.6,1,1,1.25,1.5])
            category_options=["Tous les rayons"]
            if "Category" in catalog:
                category_options += sorted(catalog["Category"].dropna().astype(str).unique().tolist())
            selected_category=filter_cols[0].selectbox("Rayon",category_options)
            product_search=filter_cols[1].text_input("Rechercher un produit",placeholder="Ex. milk, bananas…")
            price_values=sorted(catalog["AvgPrice"].dropna().unique().astype(float).tolist())
            price_choices=[None]+price_values
            price_label=lambda value: "Aucune limite" if value is None else f"{value:.2f}"
            minimum_price=filter_cols[2].selectbox("Prix moyen min",price_choices,format_func=price_label,help="Choisis un prix moyen réellement observé dans le catalogue, dans l’unité du fichier.")
            maximum_price=filter_cols[3].selectbox("Prix moyen max",price_choices,format_func=price_label,help="Choisis un prix moyen réellement observé dans le catalogue, dans l’unité du fichier.")
            max_households=max(int(catalog["Customers"].max()),1) if not catalog.empty else 1
            minimum_households=filter_cols[4].number_input("Ménages minimum",min_value=1,max_value=max_households,value=1,step=1,help="Masque les références achetées par trop peu de ménages.")
            sort_label=filter_cols[5].selectbox("Trier par",["Plus achetés","Prix le plus bas","Chiffre d’affaires","Nombre de ménages"])

        filtered_catalog=catalog.copy()
        if selected_category!="Tous les rayons" and "Category" in filtered_catalog:
            filtered_catalog=filtered_catalog[filtered_catalog["Category"].astype(str)==selected_category]
        if product_search.strip():
            filtered_catalog=filtered_catalog[filtered_catalog["Product"].astype(str).str.contains(product_search.strip(),case=False,regex=False)]
        if minimum_price is not None and maximum_price is not None and minimum_price>maximum_price:
            st.warning("Le prix minimum doit être inférieur ou égal au prix maximum.")
            filtered_catalog=filtered_catalog.iloc[0:0]
        else:
            if minimum_price is not None:
                filtered_catalog=filtered_catalog[filtered_catalog["AvgPrice"]>=minimum_price]
            if maximum_price is not None:
                filtered_catalog=filtered_catalog[filtered_catalog["AvgPrice"]<=maximum_price]
        filtered_catalog=filtered_catalog[filtered_catalog["Customers"]>=minimum_households]
        sort_columns={"Plus achetés":("Units",False),"Prix le plus bas":("AvgPrice",True),"Chiffre d’affaires":("Revenue",False),"Nombre de ménages":("Customers",False)}
        sort_column,ascending=sort_columns[sort_label]
        recommendation_sort_columns={"Plus achetés":"Units sold","Prix le plus bas":"AvgPrice","Chiffre d’affaires":"Revenue","Nombre de ménages":"Customers"}
        filtered_catalog=filtered_catalog.sort_values(sort_column,ascending=ascending)
        st.caption(f"{len(filtered_catalog):,} produits correspondent aux filtres. Les prix sont des moyennes historiques, pas des prix actuels garantis.")

        filtered_transactions=source[source["Product"].isin(filtered_catalog["Product"])].copy()
        categories=category_summary(filtered_transactions)
        if not categories.empty:
            st.markdown("#### Performance des rayons filtrés")
            show_chart(px.bar(categories.sort_values("Revenue"),x="Revenue",y="Category",orientation="h",labels={"Revenue":"Chiffre d’affaires","Category":"Rayon"},color_discrete_sequence=[accent]))
            st.dataframe(categories.rename(columns={"Category":"Rayon","Units":"Articles vendus","Revenue":"Chiffre d’affaires","Products":"Produits","Customers":"Ménages"}),use_container_width=True,hide_index=True)
        elif "Category" not in source:
            st.info("Ce fichier ne contient pas de colonne Rayon. Les filtres de recherche, prix et popularité restent disponibles.")

        st.markdown("#### Produits correspondant aux filtres")
        display_catalog=filtered_catalog.rename(columns={"Product":"Produit","Category":"Rayon","AvgPrice":"Prix moyen observé · unité du fichier","Units":"Unités achetées","Customers":"Ménages acheteurs","Revenue":"Chiffre d’affaires"})
        st.dataframe(display_catalog,use_container_width=True,hide_index=True)

        ids=sorted(df.CustomerID.dropna().unique(),key=str) if "CustomerID" in df else []
        st.markdown("#### Recommandations personnalisées")
        if ids and not filtered_catalog.empty:
            customer=st.selectbox("Choisir un ménage",ids)
            recs=recommend(df,customer,limit=max(len(catalog),1))
            if recs:
                recs_frame=pd.DataFrame(recs)
                recs_frame=recs_frame[recs_frame["Product"].isin(filtered_catalog["Product"])].merge(
                    filtered_catalog[["Product","AvgPrice","Revenue"]],on="Product",how="left"
                )
                recs_frame=recs_frame.sort_values(recommendation_sort_columns[sort_label],ascending=ascending).head(5)
                if not recs_frame.empty:
                    recs_display=recs_frame.rename(columns={"Product":"Produit","Category":"Rayon","Reason":"Pourquoi","Customers":"Ménages acheteurs","Units sold":"Unités achetées","AvgPrice":"Prix moyen observé · unité du fichier","Revenue":"Chiffre d’affaires"})
                    st.dataframe(recs_display,use_container_width=True,hide_index=True)
                else:
                    st.info("Aucune recommandation pour ce ménage ne correspond aux filtres actuels.")
            else:
                st.info("Aucune recommandation disponible. Ce ménage a peut-être déjà acheté tous les produits du catalogue.")
        elif not ids:
            st.info("Ajoutez une colonne CustomerID pour obtenir des recommandations personnalisées.")
else:
    chat_key="marketmind_chat_v2"
    if chat_key not in st.session_state: st.session_state[chat_key]=[]
    if st.button("Effacer la conversation"):
        st.session_state[chat_key]=[]
        st.rerun()
    for role,message in st.session_state[chat_key]:
        with st.chat_message(role): st.markdown(message)
    prompt=st.chat_input("Ex. recommande un produit Technology à moins de 500 $")
    if prompt:
        st.session_state[chat_key].append(("user",prompt))
        try:
            response=ask_assistant(df,prompt)
        except Exception:
            response="FastAPI n’est pas joignable. Arrête l’ancien serveur, puis lance le projet avec `.\\run_marketmind.ps1` depuis son dossier."
        st.session_state[chat_key].append(("assistant",response))
        st.rerun()
