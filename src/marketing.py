from src.analytics import overview, product_summary, monthly_sales
from src.segmentation import segment_customers

def strategies(df):
    m=overview(df); products=product_summary(df); months=monthly_sales(df); result=[]
    if not products.empty:
        top=products.iloc[0]
        result.append({"title":"Mettre en avant le produit le plus rentable","opportunity":"S’appuyer sur les produits les plus performants pour proposer des articles complémentaires.","evidence":f"{top.Product} arrive en tête du chiffre d’affaires observé ({top.Revenue:,.0f} dans l’unité du fichier) et compte {int(top.Customers)} clients.","action":f"Tester une offre groupée autour de {top.Product} avec un produit complémentaire moins vendu, puis comparer les résultats à un groupe témoin.","audience":"Clients ayant acheté des produits complémentaires et visiteurs récents.","objective":"Augmenter la découverte des produits et le chiffre d’affaires par commande.","kpis":"Taux d’ajout au panier, chiffre d’affaires par commande, conversion de l’offre groupée, marge."})
    clustered,profile,_=segment_customers(df)
    if not profile.empty:
        seg=profile.sort_values("Orders").iloc[0]
        result.append({"title":"Encourager un nouvel achat","opportunity":"Un segment avec peu de commandes observées peut répondre à un suivi pertinent après l’achat.","evidence":f"Le segment « {seg.Segment} » compte en moyenne {seg.Orders:.1f} commandes par client et {seg.Revenue:,.0f} de chiffre d’affaires par client, dans l’unité du fichier.","action":"Tester un message après achat avec des conseils utiles et une recommandation liée au produit, puis comparer le réachat à un groupe témoin.","audience":seg.Segment,"objective":"Favoriser le réachat et la fidélisation.","kpis":"Taux de réachat à 30/60 jours, désabonnements, chiffre d’affaires supplémentaire."})
    if len(months)>=2:
        change=(months.Revenue.iloc[-1]/months.Revenue.iloc[-2]-1)*100 if months.Revenue.iloc[-2] else 0
        result.append({"title":"Adapter le calendrier des campagnes","opportunity":"Les ventes mensuelles récentes ont évolué ; le calendrier peut être ajusté en surveillant les résultats.","evidence":f"Le chiffre d’affaires du dernier mois disponible a évolué de {change:+.1f}% par rapport au mois précédent.","action":"Comparer les campagnes, les produits vendus et les stocks sur ces deux mois avant de déplacer le budget.","audience":"Clients existants et nouveaux publics intéressés par les produits les plus rentables.","objective":"Aligner les dépenses sur la demande observée et suivre le rendement marketing.","kpis":"Chiffre d’affaires attribué aux campagnes, ROAS, taux de conversion, disponibilité des stocks."})
    return result
