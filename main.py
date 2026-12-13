
import os
import json
import urllib.request
import urllib.parse
import urllib.error

API_KEY = os.environ["ITAD_API_KEY"].strip()

params = urllib.parse.urlencode({
    "key": API_KEY,
    "country": "BR",
    "limit": 10
})

url = "https://api.isthereanydeal.com/deals/v2?" + params

request = urllib.request.Request(
    url,
    headers={
        "Accept": "application/json",
        "User-Agent": "GameDealsBot/1.0"
    }
)

print("Testando conexao com a API...", flush=True)

try:
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    deals = data["list"]

    print("Conexao bem-sucedida!", flush=True)
    print("Ofertas encontradas:", len(deals), flush=True)

    for item in deals:
        print(item.get("title"), flush=True)

    with open("seen_deals.json", "w") as file:
        json.dump([], file)

except urllib.error.HTTPError as e:
    print("Erro HTTP:", e.code, flush=True)
    print("Retry-After:", e.headers.get("Retry-After", "Nao informado"), flush=True)
    raise SystemExit(1)
