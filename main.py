import os
import requests
from bs4 import BeautifulSoup
import re

ISIN = "HU0000702907"
URL = f"https://www.bamosz.hu/alapoldal?isin={ISIN}"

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
        raise ValueError("Nem található az árfolyam vagy a dátum.")

    date = date_match.group(1)
    price = float(price_match.group(1).replace(",", "."))

    return date, price


def send_telegram(message):
    token = os.environ["TELEGRAM_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    response = requests.post(
        url,
        data={
            "chat_id": chat_id,
            "text": message
        },
        timeout=30
    )

    response.raise_for_status()
    print("Telegram üzenet sikeresen elküldve!")


if __name__ == "__main__":
    date, price = get_latest_price()

    message = (
        "OTP QUALITY A – TESZTÜZENET\n\n"
        f"Árfolyam dátuma: {date}\n"
        f"Aktuális árfolyam: {price:.6f} Ft\n\n"
        "Az árfolyamfigyelő kapcsolat működik!"
    )

    print(message)
    send_telegram(message)
