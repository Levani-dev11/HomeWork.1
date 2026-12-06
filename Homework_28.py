from __future__ import annotations

import argparse
import asyncio
import time
from abc import ABC, abstractmethod
from typing import Any



def normalize(text: str) -> str:
    """მოაშოროს კიდეების/ზედმეტი სივრცეები და ტექსტი რეგისტრისგან გაათავისუფლოს."""
    return " ".join(text.split()).casefold()


def read_year(text: str) -> int:
    """დააბრუნოს წელი, თუ შეყვანა მთელი რიცხვია 1450-დან მიმდინარე წლამდე."""
    text = text.strip()
    if not text.isdigit():
        raise ValueError(f"'{text}' არ არის წელი")

    year = int(text)
    current_year = time.localtime().tm_year
    if not 1450 <= year <= current_year:
        raise ValueError(f"{year} დიაპაზონს გარეთაა (1450–{current_year})")
    return year


def read_amount(text: str) -> float:
    """დააბრუნოს დადებითი თანხა; მძიმეც მიიღოს ათწილადის გამყოფად."""
    try:
        amount = float(text.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"'{text}' არ არის რიცხვი") from None

    if amount <= 0:
        raise ValueError("თანხა დადებითი უნდა იყოს")
    return amount


books_data = [
    {"title": "Harry Potter", "author": "J. K. Rowling", "year": 1997},
    {"title": "The Hobbit", "author": "J. R. R. Tolkien", "year": 1937},
    {"title": "Python Crash Course", "author": "Eric Matthes", "year": 2015},
    {"title": "Fluent Python", "author": "Luciano Ramalho", "year": 2015},
]

transactions_data = [
    {"date": "2025-05-30", "category": "საკვები", "amount": -40},
    {"date": "2025-06-02", "category": "ხელფასი", "amount": 1500},
    {"date": "2025-06-11", "category": "საკვები", "amount": -65},
    {"date": "2025-06-17", "category": "ტრანსპორტი", "amount": -12},
]


def find_books(query: str) -> list[dict[str, Any]]:
    """იპოვოს წიგნები სათაურის ნაწილობრივი დამთხვევით, რეგისტრის უგულებელყოფით."""
    query = normalize(query)
    if not query:
        return []
    return [book for book in books_data if query in normalize(book["title"])]


def books_starting_with(prefixes: str | tuple[str, ...]) -> list[dict[str, Any]]:
    """დააბრუნოს წიგნები, რომელთა სათაური ერთ-ერთ პრეფიქსზე იწყება."""
    if isinstance(prefixes, str):
        prefixes = (prefixes,)
    normalized_prefixes = tuple(normalize(prefix) for prefix in prefixes)
    return [
        book for book in books_data
        if normalize(book["title"]).startswith(normalized_prefixes)
    ]


def books_ending_with(suffix: str) -> list[dict[str, Any]]:
    suffix = normalize(suffix)
    return [book for book in books_data if normalize(book["title"]).endswith(suffix)]


def transactions_for_month(month: str) -> list[dict[str, Any]]:
    """მოძებნოს YYYY-MM თვეში შესრულებული ოპერაციები."""
    if len(month) != 7 or month[4] != "-" or not month[:4].isdigit() or not month[5:].isdigit():
        raise ValueError("თვე შეიყვანეთ YYYY-MM ფორმატით, მაგალითად 2025-06")
    return [item for item in transactions_data if item["date"].startswith(month)]


# ---------------------------------------------------------------------------
# C. კლასები, კომპოზიცია, ინკაფსულაცია, ABC და პოლიმორფიზმი
# ---------------------------------------------------------------------------

class Book:
    def __init__(self, title: str, author: str, year: int):
        self.title = " ".join(title.split())
        self.author = " ".join(author.split())
        if not self.title or not self.author:
            raise ValueError("წიგნის სათაური და ავტორი ცარიელი არ უნდა იყოს")
        self.year = read_year(str(year))

    def __str__(self) -> str:
        return f"{self.title} — {self.author} ({self.year})"


class BookManager:
    """მენეჯერს აქვს წიგნების სია; თვითონ წიგნი არ არის."""

    def __init__(self):
        self.books: list[Book] = []

    def add_book(self, book: Book) -> None:
        if not isinstance(book, Book):
            raise TypeError("BookManager-ში მხოლოდ Book ობიექტი ემატება")
        self.books.append(book)

    def show_all(self) -> None:
        if not self.books:
            print("სია ცარიელია")
            return
        for number, book in enumerate(self.books, start=1):
            print(f"{number}. {book}")

    def search_by_title(self, query: str) -> list[Book]:
        query = normalize(query)
        if not query:
            return []
        return [book for book in self.books if query in normalize(book.title)]


class Account:
    def __init__(self, owner: str, balance: float = 0):
        self.owner = " ".join(owner.split())
        if not self.owner:
            raise ValueError("ანგარიშის მფლობელის სახელი ცარიელი არ უნდა იყოს")
        if balance < 0:
            raise ValueError("საწყისი ბალანსი უარყოფითი ვერ იქნება")
        self._balance = 0.0
        if balance > 0:
            self.deposit(balance)

    @property
    def balance(self) -> float:
        """ბალანსი წასაკითხია; მისი შეცვლა deposit/withdraw-ით ხდება."""
        return self._balance

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("შესატანი თანხა დადებითი უნდა იყოს")
        self._balance += amount

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("გასატანი თანხა დადებითი უნდა იყოს")
        if amount > self._balance:
            raise ValueError(f"არასაკმარისი ბალანსი: {self._balance:.2f}")
        self._balance -= amount


class Transaction(ABC):
    def __init__(self, amount: float, category: str, date: str):
        if amount <= 0:
            raise ValueError("თანხა დადებითი უნდა იყოს")
        if not category.strip() or not date.strip():
            raise ValueError("კატეგორია და თარიღი ცარიელი არ უნდა იყოს")
        self.amount = amount
        self.category = " ".join(category.split())
        self.date = date.strip()

    @abstractmethod
    def signed_amount(self) -> float:
        """შემოსავალი დადებითია, ხარჯი კი უარყოფითი."""
        raise NotImplementedError

    def __str__(self) -> str:
        return f"{self.date} | {self.category:<10} | {self.signed_amount():>8.2f}"


class Income(Transaction):
    def signed_amount(self) -> float:
        return self.amount


class Expense(Transaction):
    def __init__(self, amount: float, category: str, date: str, comment: str = ""):
        super().__init__(amount, category, date)
        self.comment = comment.strip()

    def signed_amount(self) -> float:
        return -self.amount


def run_local_demo() -> None:
    print("=== სტრინგები და ძებნა ===")
    print("ნორმალიზაცია:", normalize("  PYTHON   Crash Course  "))
    print("Python-ის წიგნები:", [book["title"] for book in find_books(" PYTHON ")])
    print("The-ით დაწყებული:", [book["title"] for book in books_starting_with("The ")])
    print("Python-ით დასრულებული:", [book["title"] for book in books_ending_with("Python")])
    june = transactions_for_month("2025-06")
    print("ივნისის ოპერაციები:", len(june), "ჯამი:", sum(item["amount"] for item in june))

    print("\n=== BookManager ===")
    manager = BookManager()
    manager.add_book(Book("Harry Potter", "J. K. Rowling", 1997))
    manager.add_book(Book("Fluent Python", "Luciano Ramalho", 2015))
    manager.add_book(Book("Python Crash Course", "Eric Matthes", 2015))
    manager.show_all()
    print("ძებნა:", [str(book) for book in manager.search_by_title("  PYTHON ")])

    print("\n=== Account ===")
    account = Account("ემზარი", 100)
    account.deposit(50)
    account.withdraw(20)
    print(f"{account.owner}-ის ბალანსი: {account.balance:.2f}")

    print("\n=== Transaction / პოლიმორფიზმი ===")
    history: list[Transaction] = [
        Income(1500, "ხელფასი", "2025-06-02"),
        Expense(65, "საკვები", "2025-06-11", "სუპერმარკეტი"),
        Expense(12, "ტრანსპორტი", "2025-06-17"),
    ]
    for item in history:
        print(item)
    print("ბალანსი:", sum(item.signed_amount() for item in history))


# ---------------------------------------------------------------------------
# D. requests და Rick and Morty API
# ---------------------------------------------------------------------------

BASE_URL = "https://rickandmortyapi.com/api"
TIMEOUT = 10


def search_characters(name: str, status: str | None = None) -> list[dict[str, Any]]:
    """მოძებნოს პერსონაჟები; შედეგის არქონისას დააბრუნოს ცარიელი სია."""
    try:
        import requests
    except ImportError as error:
        raise RuntimeError("ონლაინ ძებნისთვის დააყენეთ requests: python -m pip install requests") from error

    params: dict[str, str] = {"name": name.strip()}
    if status:
        params["status"] = status.strip()

    try:
        response = requests.get(f"{BASE_URL}/character/", params=params, timeout=TIMEOUT)
        if response.status_code == 404:
            return []
        response.raise_for_status()
        return response.json().get("results", [])
    except requests.exceptions.RequestException as error:
        print("ქსელის შეცდომა:", error)
        return []


def fetch_all_characters(name: str, max_pages: int = 5) -> list[dict[str, Any]]:
    """მიჰყვეს API-ის next ბმულებს, მაგრამ არ გაიაროს max_pages-ზე მეტი გვერდი."""
    if max_pages < 1:
        raise ValueError("max_pages მინიმუმ 1 უნდა იყოს")
    try:
        import requests
    except ImportError as error:
        raise RuntimeError("ონლაინ ძებნისთვის დააყენეთ requests: python -m pip install requests") from error

    collected: list[dict[str, Any]] = []
    url: str | None = f"{BASE_URL}/character/"
    params: dict[str, str] | None = {"name": name.strip()}
    pages = 0

    while url and pages < max_pages:
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT)
            if response.status_code == 404:
                break
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.RequestException as error:
            print("ქსელის შეცდომა:", error)
            break

        collected.extend(data.get("results", []))
        url = data.get("info", {}).get("next")
        params = None  # შემდეგ გვერდის URL-ში პარამეტრები უკვე დევს.
        pages += 1
    return collected


def run_rick_morty_demo() -> None:
    characters = search_characters("  rick ", status="alive")
    print("ნაპოვნია:", len(characters))
    for character in characters[:3]:
        print(character["name"], "|", character["status"], "|", character["species"])
    if not characters:
        print("პერსონაჟები ვერ მოიძებნა ან API დროებით მიუწვდომელია")

    all_ricks = fetch_all_characters("rick", max_pages=2)
    print("პირველ ორ გვერდზე ნაპოვნია:", len(all_ricks))


# ---------------------------------------------------------------------------
# E. asyncio + aiohttp და Open-Meteo
# ---------------------------------------------------------------------------

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
CURRENT = "temperature_2m,wind_speed_10m,weather_code"
CITIES = ["თბილისი", "ბათუმი", "ქუთაისი", "London", "Tokyo"]
WEATHER_CODES = {
    0: "მოწმენდილი",
    1: "ძირითადად მოწმენდილი",
    2: "ნაწილობრივ მოღრუბლული",
    3: "მოღრუბლული",
    45: "ნისლი",
    48: "ნისლი და ჭირხლი",
    51: "მსუბუქი ჟინჟღლი",
    53: "ჟინჟღლი",
    55: "ძლიერი ჟინჟღლი",
    61: "მსუბუქი წვიმა",
    63: "წვიმა",
    65: "ძლიერი წვიმა",
    71: "მსუბუქი თოვა",
    73: "თოვა",
    75: "ძლიერი თოვა",
    80: "წვიმის მსუბუქი შხაპუნი",
    81: "წვიმის შხაპუნი",
    82: "ძლიერი წვიმის შხაპუნი",
    95: "ჭექა-ქუხილი",
}


async def get_coordinates(session: Any, city: str) -> dict[str, Any] | None:
    """ქალაქის სახელი გადააქციოს კოორდინატებად; თუ ვერ იპოვა, დააბრუნოს None."""
    params = {"name": city.strip(), "count": 1, "language": "ka"}
    async with session.get(GEOCODING_URL, params=params) as response:
        response.raise_for_status()
        data = await response.json()

    results = data.get("results")
    if not results:
        return None
    place = results[0]
    return {
        "name": place["name"],
        "country": place.get("country", "?"),
        "latitude": place["latitude"],
        "longitude": place["longitude"],
    }


async def get_current_weather(session: Any, latitude: float, longitude: float) -> dict[str, Any]:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": CURRENT,
        "timezone": "auto",
    }
    async with session.get(FORECAST_URL, params=params) as response:
        response.raise_for_status()
        data = await response.json()
    return data["current"]


async def fetch_city(session: Any, city: str) -> dict[str, Any]:
    """ერთი ქალაქისთვის ჯერ კოორდინატები, შემდეგ ამინდის მიმდინარე მონაცემები წამოიღოს."""
    place = await get_coordinates(session, city)
    if place is None:
        return {"city": city, "error": "ქალაქი ვერ მოიძებნა"}

    current = await get_current_weather(session, place["latitude"], place["longitude"])
    code = current.get("weather_code")
    return {
        "city": city,
        "name": place["name"],
        "country": place["country"],
        "temperature": current["temperature_2m"],
        "wind": current["wind_speed_10m"],
        "description": WEATHER_CODES.get(code, "უცნობი"),
        "time": current.get("time", ""),
    }


async def safe_fetch_city(session: Any, city: str, aiohttp: Any) -> dict[str, Any]:
    """ერთი ქალაქის ქსელურმა შეცდომამ დანარჩენების წამოღება არ შეაჩეროს."""
    try:
        return await fetch_city(session, city)
    except (aiohttp.ClientError, asyncio.TimeoutError) as error:
        return {"city": city, "error": f"ქსელის შეცდომა ({type(error).__name__})"}


async def fetch_all_cities(cities: list[str]) -> list[dict[str, Any]]:
    try:
        import aiohttp
    except ImportError as error:
        raise RuntimeError("ამინდის მაგალითისთვის დააყენეთ aiohttp: python -m pip install aiohttp") from error

    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        tasks = [safe_fetch_city(session, city, aiohttp) for city in cities]
        return await asyncio.gather(*tasks)


def run_weather_demo() -> None:
    start = time.perf_counter()
    results = asyncio.run(fetch_all_cities(CITIES + ["Atlantida123"]))
    print(f"ასინქრონულად: {time.perf_counter() - start:.2f} წმ\n")
    for item in results:
        if "error" in item:
            print(f"{item['city']}: {item['error']}")
        else:
            print(
                f"{item['name']}, {item['country']}: "
                f"{item['temperature']}°C, ქარი {item['wind']} კმ/სთ, "
                f"{item['description']} ({item['time']})"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="ლექცია 28-ის Python მაგალითები")
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("local", "rick-morty", "weather"),
        default="local",
        help="local: ოფლაინ მაგალითები; დანარჩენი ორი რეჟიმი ინტერნეტს მოითხოვს",
    )
    args = parser.parse_args()

    if args.mode == "rick-morty":
        run_rick_morty_demo()
    elif args.mode == "weather":
        run_weather_demo()
    else:
        run_local_demo()


if __name__ == "__main__":
    main()
