"""Message template for Leboncoin listings (the only site where you can negotiate).
"""

import math
from offer import Offer

def _offered_price(price: float) -> str:
    return f"{math.floor(price * 0.85 / 5) * 5} €"  # about -15%, rounded to 5 €


def draft(offer: Offer, first_name: str) -> str:
    proposal = (f"Si le meuble est toujours disponible, seriez-vous d'accord pour "
                f"{_offered_price(offer.price)} ? Je peux venir le chercher rapidement.\n\n") if offer.price else ""
    return (
        f"Bonjour,\n\n"
        f"Votre annonce « {offer.title} » m'intéresse.\n"
        f"- Pouvez-vous me confirmer les dimensions exactes (largeur x profondeur x hauteur) ?\n"
        f"- Y a-t-il des rayures ou des défauts ?\n\n"
        f"{proposal}"
        f"Merci et bonne journée,\n{first_name}"
    )
