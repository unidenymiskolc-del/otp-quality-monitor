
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


if __name__ == "__main__":
    date, price = get_latest_price()
    print("OTP Quality A")
    print("Dátum:", date)
    print("Árfolyam:", price)
