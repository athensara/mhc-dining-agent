import datetime
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://menu.mtholyoke.edu/shortmenu.aspx"

def get_mhc_menu(meal_period: str = "Lunch", location_num: str = "40") -> dict:
    """
    Scrapes MHC Dining Commons menu for a given date and meal period ('Breakfast', 'Lunch', 'Dinner').
    Returns a dictionary grouped by station: { "WOK": ["Item 1", "Item 2"], ... }
    """
    today_str = datetime.date.today().strftime("%m/%d/%Y")
    params = {
        "sName": "Mount Holyoke College Dining Services",
        "locationNum": location_num,
        "locationName": "Dining Commons",
        "naFlag": "1",
        "WeeksMenus": "This Week's Menus",
        "myaction": "read",
        "dtdate": today_str
    }

    response = requests.get(BASE_URL, params=params, timeout=15)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    stations = {}
    current_station = "General"

    # FoodPro renders stations in 'shortmenucats' and dishes in 'shortmenurecipes'
    for row in soup.find_all(["div", "tr"]):
        cat = row.find(class_="shortmenucats")
        if cat:
            station_name = cat.get_text(strip=True).replace("--", "").strip()
            if station_name:
                current_station = station_name
                stations.setdefault(current_station, [])

        recipe = row.find(class_="shortmenurecipes")
        if recipe:
            dish_name = recipe.get_text(strip=True)
            # Extract dietary tags (e.g., Vegan, Gluten Free) from alt text of icons
            tags = [
                img.get("alt", "").strip()
                for img in row.find_all("img")
                if img.get("alt")
            ]
            label = f"{dish_name} ({', '.join(tags)})" if tags else dish_name
            if label not in stations.get(current_station, []):
                stations.setdefault(current_station, []).append(label)

    return {k: v for k, v in stations.items() if v}

if __name__ == "__main__":
    print(get_mhc_menu("Lunch"))
