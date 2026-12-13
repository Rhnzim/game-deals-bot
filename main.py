
import os
import json
import time
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

API_KEY = os.environ["ITAD_API_KEY"].strip()
WEBHOOK = os.environ["DISCORD_WEBHOOK"].strip()

STATE_FILE = Path("seen_deals.json")
API_URL = "https://api.isthereanydeal.com/deals/v2"

def get_deals():
    deals = []
    offset = 0

    for page in range(100):
        params = urllib.parse.urlencode({
            "key": API_KEY,
            "country": "BR",
            "limit": 200,
            "offset": offset
        })

        request = urllib.request.Request(
            f"{API_URL}?{params}",
            headers={
                "Accept": "application/json",
                "User-Agent": "GameDealsBot/1.0"
            }
        )

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = json.loads(response.read().decode("utf-8"))

        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("Limite da API atingido.")
                print("Retry-After:", e.headers.get("Retry-After", "Nao informado"))
                raise SystemExit(1)
            raise

        deals.extend(data.get("list", []))

        print("Pagina consultada:", page + 1)
        print("Ofertas encontradas:", len(deals))

        if not data.get("hasMore"):
            return deals

        next_offset = data.get("nextOffset", offset + 200)

        if next_offset <= offset:
            raise RuntimeError("Erro na paginacao da API")

        offset = next_offset
        time.sleep(10)

    raise RuntimeError("Limite de paginas atingido")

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
            "color": 10181046,
            "description": (
                f"**Loja:** {store}\n"
                f"**Preco:** {currency} {amount:.2f}\n"
                f"**Desconto:** {discount}%\n\n"
                f"[Ver promocao]({url})"
            ),
            "footer": {
                "text": "Fonte: IsThereAnyDeal"
            }
        }]
    }

    request = urllib.request.Request(
        WEBHOOK,
        data=json.dumps(message).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "GameDealsBot/1.0"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        response.read()

    time.sleep(1)

def main():
    deals = get_deals()

    old_signatures = set()

    if STATE_FILE.exists():
        old_signatures = set(
            json.loads(STATE_FILE.read_text(encoding="utf-8"))
        )

        for item in deals:
            if deal_signature(item) not in old_signatures:
                send_message(item)
                print("Promocao enviada:", item.get("title"))
    else:
        print("Primeira execucao: registrando ofertas existentes.")

    new_signatures = {
        deal_signature(item) for item in deals
    }

    STATE_FILE.write_text(
        json.dumps(sorted(new_signatures), ensure_ascii=False),
        encoding="utf-8"
    )

    print("Consulta concluida.")
    print("Ofertas encontradas:", len(deals))

if __name__ == "__main__":
    main()
