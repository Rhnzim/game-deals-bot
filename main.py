import os
import json
import urllib.request
import urllib.parse
from pathlib import Path

API_KEY = os.environ["ITAD_API_KEY"]
WEBHOOK = os.environ["DISCORD_WEBHOOK"]

STATE_FILE = Path("seen_deals.json")
API_URL = "https://api.isthereanydeal.com/deals/v2"

def get_deals():
    deals = []
    offset = 0

    while True:
        params = urllib.parse.urlencode({
            "country": "BR",
            "limit": 200,
            "offset": offset,
            "sort": "-cut"
        })

        request = urllib.request.Request(
            f"{API_URL}?{params}",
            headers={"ITAD-API-Key": API_KEY}
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        deals.extend(data.get("list", []))

        if not data.get("hasMore"):
            break

        offset = data.get("nextOffset", offset + 200)

    return deals

def deal_signature(item):
    deal = item.get("deal", {})
    shop = deal.get("shop", {})
    price = deal.get("price", {})

    return "|".join([
        str(item.get("id", "")),
        str(shop.get("id", "")),
        str(price.get("amount", "")),
        str(deal.get("cut", ""))
    ])

def send_message(item):
    deal = item.get("deal", {})
    shop = deal.get("shop", {})
    price = deal.get("price", {})

    title = item.get("title", "Jogo")
    store = shop.get("name", "Loja")
    amount = price.get("amount", 0)
    currency = price.get("currency", "BRL")
    discount = deal.get("cut", 0)
    url = deal.get("url", "")

    message = {
        "embeds": [{
            "title": f"🎮 {title}",
            "url": url,
            "description": (
                f"**Loja:** {store}\n"
                f"**Preço:** {currency} {amount}\n"
                f"**Desconto:** {discount}%\n\n"
                f"[Ver promoção]({url})"
            )
        }]
    }

    payload = json.dumps(message).encode("utf-8")
    request = urllib.request.Request(
        WEBHOOK,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        response.read()

def main():
    deals = get_deals()

    old_signatures = set()
    if STATE_FILE.exists():
        old_signatures = set(
            json.loads(STATE_FILE.read_text(encoding="utf-8"))
        )

    new_signatures = {
        deal_signature(item) for item in deals
    }

    if not old_signatures:
        print("Primeira execução: cadastrando promoções existentes.")
    else:
        for item in deals:
            signature = deal_signature(item)
            if signature not in old_signatures:
                send_message(item)
                print("Promoção enviada:", item.get("title"))

    STATE_FILE.write_text(
        json.dumps(sorted(new_signatures), ensure_ascii=False),
        encoding="utf-8"
    )

    print("Consulta concluída. Ofertas encontradas:", len(deals))

if __name__ == "__main__":
    main()
