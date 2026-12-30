
import os
import json
import base64
import requests
from bs4 import BeautifulSoup
import re

ISIN = "HU0000702907"
URL = f"https://www.bamosz.hu/alapoldal?isin={ISIN}"

REPO = os.environ["GITHUB_REPOSITORY"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
STATE_PATH = "data/state.json"


def get_latest_price():
    response = requests.get(
        URL,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    text = soup.get_text(" ", strip=True)

    date_match = re.search(
        r"Dátum:\s*(\d{4}\.\d{2}\.\d{2}\.)",
        text
    )
    price_match = re.search(
        r"Árfolyam:\s*([\d,]+)",
        text
    )

    if not date_match or not price_match:
        raise ValueError("Az árfolyam vagy a dátum nem található.")

    return (
        date_match.group(1),
        float(price_match.group(1).replace(",", "."))
    )


def github_request(method, path, **kwargs):
    api = f"https://api.github.com/repos/{REPO}/contents/{path}"

    response = requests.request(
        method,
        api,
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json"
        },
        timeout=30,
        **kwargs
    )
    return response


def load_state():
    response = github_request("GET", STATE_PATH)

    if response.status_code == 404:
        return None, None

    response.raise_for_status()
    data = response.json()

    content = base64.b64decode(data["content"]).decode("utf-8")
    return json.loads(content), data["sha"]


def save_state(date, price, sha):
    state = {
        "date": date,
        "price": price
    }

    content = base64.b64encode(
        json.dumps(state, ensure_ascii=False).encode("utf-8")
    ).decode("ascii")

    payload = {
        "message": f"OTP árfolyam állapot frissítése: {date}",
        "content": content,
        "branch": "main"
    }

    if sha:
        payload["sha"] = sha

    response = github_request(
        "PUT", STATE_PATH, json=payload
    )
    response.raise_for_status()


def send_telegram(message):
    token = os.environ["TELEGRAM_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data={"chat_id": chat_id, "text": message},
        timeout=30
    )
    response.raise_for_status()


def main():
    date, price = get_latest_price()
    old_state, sha = load_state()

    print(f"Jelenlegi árfolyam: {price}")
    print(f"Árfolyam dátuma: {date}")

    # Első futás: kiinduló érték elmentése
    if old_state is None:
        save_state(date, price, None)
        print("Kiinduló árfolyam elmentve.")
        return

    old_date = old_state["date"]
    old_price = float(old_state["price"])

    # Nincs új árfolyam
    if date == old_date:
        print("Nincs új árfolyam. Nincs értesítés.")
        return

    if date < old_date:
        raise ValueError("A lekért árfolyam régebbi a mentettnél.")

    change = ((price - old_price) / old_price) * 100
    change_stat = ((price - 11.063085) / 11.063085) * 100

    message = (
        "OTP QUALITY A – ÚJ ÁRFOLYAM\n\n"
        f"Dátum: {date}\n"
        f"Új árfolyam: {price:.6f} Ft\n"
        f"Előző árfolyam: {old_price:.6f} Ft\n"
        f"Változás: {change:+.2f}%\n"
        f"Változás_stat: {change_stat:+.2f}%"
    )

    send_telegram(message)

    # Csak sikeres értesítés után mentjük az új értéket
    save_state(date, price, sha)

    print("Új árfolyam értesítés elküldve.")


if __name__ == "__main__":
    main()
