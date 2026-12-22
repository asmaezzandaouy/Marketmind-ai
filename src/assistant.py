from unicodedata import normalize
import re

from src.analytics import overview,product_summary,monthly_sales,category_summary
from src.segmentation import segment_customers
from src.recommendations import recommend_by_preferences

def _normalize(text):
    text=text.casefold().replace("’"," ").replace("‘"," ").replace("'"," ")
    return "".join(ch for ch in normalize("NFD", text) if ch not in "\u0300\u0301\u0302\u0308")

def _extract_budget(q):
    patterns=[
        r"(?:budget(?:\s+(?:de|of))?|max(?:imum)?(?:\s+(?:de|of))?|moins\s+de|sous|under|below|up\s+to|jusqu['’]?a)\s*[:=]?\s*(?:€|\$)?\s*(\d+(?:[.,]\d+)?)",
        r"(\d+(?:[.,]\d+)?)\s*(?:€|euros?|dollars?|\$)",
    ]
    for pattern in patterns:
        match=re.search(pattern,q)
        if match:
            return float(match.group(1).replace(",","."))
    return None

def answer_question(question,df):
    q=_normalize(question); m=overview(df); p=product_summary(df); months=monthly_sales(df)
    french=any(w in q for w in ["combien","quel","quelle","quels","quelles","produit","client","ventes","revenu","generer","fidel","ameliorer","recommande","conseille","cherche","besoin","budget","pour","moins de","moins cher","bureau","voyage","maison","meuble","mobilier","chaise","maquillage","beaute","bebe","technologie","electronique","parapharmacie","alimentaire","mode","sante"])
    has_data=not df.empty
    asks_count=any(w in q for w in ["combien","nombre de clients","how many","how much"]) and any(w in q for w in ["client","customer","produit","product"])
    if asks_count:
        if french and "RelativeDay" in df:
            return f"L’échantillon chargé contient **{m['customers']:,} ménages uniques** et **{m['products']:,} références produit distinctes**. Chiffre d’affaires observé dans cet échantillon : **{m['revenue']:,.2f}** (unité du fichier)."
        if french: return f"Les données chargées contiennent **{m['customers']:,} clients** et **{m['products']:,} produits**. Chiffre d’affaires calculé : **{m['revenue']:,.2f}** (unité de prix du fichier)." if has_data else "Aucune donnée n’est chargée. Importez un fichier CSV ou Excel pour obtenir ces nombres."
        return f"The loaded data contains **{m['customers']:,} customers** and **{m['products']:,} products**. Calculated revenue: **{m['revenue']:,.2f}** in the file's price unit." if has_data else "No data is loaded. Import a CSV or Excel file to get these counts."
    category_intent=any(w in q for w in ["categorie","category","categories","rayon","rayons","departement","departements","department","departments"]) and not any(w in q for w in ["produit","product","moins cher","prix","cheapest","lowest price","recommand","recommend"])
    if category_intent:
        summary=category_summary(df)
        if summary.empty:
            return "La colonne catégorie n’est pas disponible dans les données chargées." if french else "The loaded data does not include a category column."
        category_names=summary.Category.dropna().astype(str).drop_duplicates().tolist()
        performance_question=any(w in q for w in ["revenu","chiffre d affaires","vente","vend","revenue","sales","performance","meilleur","top"])
        if not performance_question:
            if french:
                return "Catégories présentes dans les données : " + ", ".join(f"**{name}**" for name in category_names) + "."
            return "Categories present in the data: " + ", ".join(f"**{name}**" for name in category_names) + "."
        metric="Revenue" if any(w in q for w in ["revenu","chiffre d affaires","revenue"]) else "Units"
        row=summary.sort_values(metric,ascending=False).iloc[0]
        if french:
            measure="chiffre d’affaires" if metric=="Revenue" else "quantité vendue"
            value=f"{row.Revenue:,.2f} (unité de prix du fichier)" if metric=="Revenue" else f"{int(row.Units):,} articles"
            return f"La catégorie en tête par {measure} est **{row.Category}** : {value}. C’est un résultat observé dans les données chargées."
        measure="revenue" if metric=="Revenue" else "units sold"
        suffix="in the file's price unit" if metric=="Revenue" else "units"
        return f"The leading category by {measure} is **{row.Category}**: {row[metric]:,.2f} {suffix}. This is observed in the loaded data."
    recommendation_intent=any(w in q for w in ["recommand","recommend","suggest","sugger","conseill","cherche","recherche","besoin","budget","acheter","buy","choisir","choose","quel produit pour","quels produits pour","what should i buy","cheap","under","below","moins de","moins cher","moins chers","coutent le moins cher","coutent moins cher","prix le plus bas","prix les plus bas","cheapest","lowest price","jusqu","voyage","voyager","travel","bureau","office","travail","work","maison","home","meuble","mobilier","chaise","chair","furniture","office supplies","fourniture","table","cadeau","gift","boisson","boire","drink","the","gourde","bouteille","tasse","mug","bottle","cup","maquillage","makeup","beauty","beaute","bebe","baby","kids","enfant","tech","technologie","technology","electronics","electronique","computing","parapharmacie","pharmacy","health","sante","alimentaire","food","fashion","mode","skincare","soin","soghaat"])
    if recommendation_intent:
        if not has_data:
            return "Importe un fichier de ventes pour obtenir des recommandations basées sur le catalogue et les achats." if french else "Import sales data to get recommendations based on the catalog and observed purchases."
        budget=_extract_budget(q)
        criterion="cheapest" if any(w in q for w in ["moins cher","pas cher","petit budget","budget serre","economique","abordable","prix bas","cheap","lowest price","le moins cher"]) else "revenue" if any(w in q for w in ["chiffre d affaires","revenu","revenue","best seller","meilleures ventes"]) else "popular"
        result=recommend_by_preferences(df,q,budget=budget,criterion=criterion)
        if not result["items"]:
            if result["needs"] and not result["need_matched"]:
                return "Je ne trouve pas d’article dans une catégorie ou avec un nom correspondant à ce besoin dans le catalogue chargé. Essaie une autre catégorie ou un autre besoin." if french else "I couldn't match that need to a category or product name in the loaded catalog. Try another category or need."
            if budget is not None:
                return f"Je n’ai pas trouvé de produit correspondant sous **{budget:,.2f}** dans l’unité de prix du fichier. Essaie un budget supérieur ou un autre besoin." if french else f"I couldn't find a matching product at or below **{budget:,.2f} in the file's price unit**. Try a higher budget or another need."
            return "Je ne trouve pas assez d’informations produit dans les données pour faire une recommandation." if french else "There is not enough product information in the data to make a recommendation."
        if french:
            lines=[f"- **{i['Product']}**"+(f" ({i['Category']})" if i.get("Category") else "")+f" — prix moyen observé **{i['AvgPrice']:,.2f}** (unité du fichier), acheté {i['Units']:,} fois par {i['Customers']:,} clients." for i in result["items"]]
            basis="La catégorie correspond au besoin indiqué" if result.get("category_matched") else "Le nom correspond au besoin indiqué" if result["need_matched"] else "Sans description détaillée, je classe les articles d’après leur popularité observée"
            if criterion=="cheapest": basis="J’ai privilégié les prix moyens observés les plus bas"
            elif criterion=="revenue": basis="J’ai privilégié le chiffre d’affaires mesuré"
            budget_note=f" Budget respecté : prix unitaire moyen inférieur ou égal à {budget:,.2f} dans l’unité du fichier." if budget is not None else ""
            if "RelativeDay" in df:
                caveat=" Les montants sont des moyennes historiques enregistrées par unité de quantité dans cet échantillon ; ils ne garantissent pas le prix actuel ni le prix du conditionnement complet."
            else:
                caveat=" Les données ne décrivent pas les caractéristiques ou la qualité des produits." if any(w in q for w in ["qualite","quality","durable","eco","ecologique"]) else " Les prix indiqués sont des moyennes historiques."
            if "RelativeDay" in df:
                lines=[f"- **{i['Product']}**"+(f" ({i['Category']})" if i.get("Category") else "")+f" — montant moyen observé **{i['AvgPrice']:,.2f}** par unité de quantité (unité du fichier), {i['Units']:,} unités achetées par {i['Customers']:,} ménages." for i in result["items"]]
                if any(i["Customers"]<5 for i in result["items"]):
                    caveat+=" Certaines références reposent sur moins de 5 ménages ; leur prix moyen peut être atypique ou lié à une promotion."
            return f"Voici des suggestions. {basis}.{budget_note}\n\n"+"\n".join(lines)+caveat
        lines=[f"- **{i['Product']}** — average observed price **{i['AvgPrice']:,.2f}** in the file's price unit; bought {i['Units']:,} times by {i['Customers']:,} customers." for i in result["items"]]
        basis="The product name matches your stated need" if result["need_matched"] else "Without detailed product descriptions, I ranked items by observed popularity"
        if criterion=="cheapest": basis="I prioritized the lowest observed average prices"
        elif criterion=="revenue": basis="I prioritized measured revenue"
        budget_note=f" Budget respected: average unit price is at or below {budget:,.2f} in the file's price unit." if budget is not None else ""
        return f"Here are some suggestions. {basis}.{budget_note}\n\n"+"\n".join(lines)+" Prices are historical averages."
    most_purchased=any(w in q for w in ["plus achete","plus vendu","most purchased","most bought","best selling","best-selling","highest units"])
    if most_purchased:
        if p.empty:
            return "Aucune donnée produit n’est disponible pour comparer les quantités achetées." if french else "No product data is available to compare purchased quantities."
        top=p.sort_values("Units",ascending=False).iloc[0]
        if french and "RelativeDay" in df:
            return f"**{top.Product}** est le produit acheté en plus grande quantité dans l’échantillon : **{int(top.Units):,} unités**, par **{int(top.Customers):,} ménages**. C’est un résultat observé."
        if french:
            return f"**{top.Product}** est le produit le plus acheté : **{int(top.Units):,} unités**, par **{int(top.Customers):,} clients**. C’est un résultat observé."
        return f"**{top.Product}** is the most purchased product: **{int(top.Units):,} units** across **{int(top.Customers):,} customers**. This is an observed result."
    asks_product=any(w in q for w in ["produit","product","promote","promouvoir","vend","sell","generer","generates","genere","revenue","chiffre d affaires"])
    if asks_product:
        if p.empty: return "Aucune donnée produit n’est disponible. Importez des transactions pour obtenir le produit générant le plus de revenus." if french else "No product data is available. Import transactions to find the product generating the most revenue."
        top=p.iloc[0]
        return f"**{top.Product}** génère le plus de revenus dans les données chargées : **{top.Revenue:,.2f}** (unité du fichier), avec {int(top.Customers)} clients. C’est un résultat observé, pas une prévision." if french else f"**{top.Product}** currently leads by revenue (**{top.Revenue:,.2f}** in the file's price unit) across {int(top.Customers)} customers. This is an observed result, not a forecast."
    if any(w in q for w in ["segment","customer group","groupe de clients","segment de clients"]):
        _,profile,_=segment_customers(df)
        if profile.empty: return "Pas assez de données pour calculer des segments clients." if french else "There is not enough data to calculate customer segments."
        row=profile.sort_values("Revenue",ascending=False).iloc[0]
        return f"Le segment au chiffre d’affaires moyen par client le plus élevé est **{row.Segment}** : {row.Revenue:,.2f} (unité du fichier) et {row.Orders:.1f} commandes en moyenne." if french else f"The highest average revenue per customer is in **{row.Segment}**: {row.Revenue:,.2f} in the file's price unit across {row.Orders:.1f} average orders."
    if any(w in q for w in ["trend","sales","forecast","evolution","evolue","vente","ventes","prevision"]):
        forecast_question=any(w in q for w in ["forecast","prevision","prevoir","prevoy","predict","prediction","prochain mois","mois prochain","next month"])
        if "RelativeDay" in df and forecast_question:
            return "Ce jeu ne contient pas de dates calendrier réelles, donc je ne peux pas établir une prévision calendaire fiable. Je peux comparer ses périodes relatives de 30 jours." if french else "This dataset has no real calendar dates, so I can't provide a reliable calendar forecast. I can compare its relative 30-day periods."
        if len(months)<2: return "Pas assez d’historique daté pour comparer les ventes mensuelles." if french else "There is not enough dated history to compare monthly sales."
        change=(months.Revenue.iloc[-1]/months.Revenue.iloc[-2]-1)*100 if months.Revenue.iloc[-2] else 0
        if "RelativeDay" in df:
            period=int(months.Month.iloc[-1])
            if french: return f"La période relative de 30 jours n°{period} totalise {months.Revenue.iloc[-1]:,.2f} (unité du fichier), soit {change:+.1f}% par rapport à la période précédente. Le jeu ne fournit pas de dates calendrier réelles."
            return f"Relative 30-day period {period} totals {months.Revenue.iloc[-1]:,.2f} in the file's price unit, a {change:+.1f}% change from the previous period. The dataset does not provide real calendar dates."
        return f"Le dernier mois disponible totalise {months.Revenue.iloc[-1]:,.2f} (unité du fichier), soit {change:+.1f}% par rapport au mois précédent. C’est une comparaison observée, pas une prévision." if french else f"Revenue in the latest available month was {months.Revenue.iloc[-1]:,.2f} in the file's price unit, a {change:+.1f}% change from the previous month. This is an observed comparison, not a forecast."
    if any(w in q for w in ["retain","retention","loyal","fidel","retenir"]):
        return f"Les données contiennent {m['customers']:,} clients. Testez un message après achat auprès des clients avec une seule journée d’achat, puis comparez le taux de réachat à un groupe témoin." if french else f"The dataset contains {m['customers']:,} customers. Test a post-purchase follow-up for customers with one observed order, then compare repeat rates against a holdout."
    greeting=q.strip(" !?.;,:\t\n")
    if greeting in {"hi","hello","hey","good morning","good afternoon"}:
        return "Hi! I can help you explore your customer and sales data. Try asking which product earns the most or how sales changed last month."
    if greeting in {"bonjour","salut","coucou","bonsoir"}:
        return "Bonjour ! Je peux t’aider à explorer les données clients et les ventes. Demande-moi par exemple quel produit génère le plus de revenus ou comment les ventes ont évolué."
    return f"Je peux répondre sur les données chargées : {m['customers']:,} clients, {m['products']:,} produits et {m['revenue']:,.2f} de chiffre d’affaires (unité du fichier). Demande-moi aussi une recommandation en précisant ton besoin et ton budget." if french else f"I can answer using the loaded data: {m['customers']:,} customers, {m['products']:,} products, and {m['revenue']:,.2f} in revenue (file's price unit). You can also ask for a product recommendation with your need and budget."
