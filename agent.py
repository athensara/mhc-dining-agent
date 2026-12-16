import json
import os
import requests
from google import genai
from scraper import get_mhc_menu

def build_meal_recommendations(menu: dict, prefs: dict, meal_period: str) -> str:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    prompt = f"""
    You are a personalized Mount Holyoke College dining assistant ("What Should I Eat Today").
    Meal Period: {meal_period}
    User Profile: {json.dumps(prefs)}
    Today's Dining Commons Stations & Items: {json.dumps(menu)}

    Task:
    1. Filter out anything containing the user's allergens ({prefs['allergens']}) or items to avoid ({prefs['avoid']}).
    2. Build 3 cohesive, realistic meal combinations by pairing items across stations (e.g., protein from Classics/Baraka + veggies from Harvest + grains from Wok/Global).
    3. Match each option to a vibe (e.g., "The Healthiest/Easiest Choice", "Warm & Comforting", "High-Protein Fuel").
    4. Return ONLY clean HTML snippets (no markdown ```html fences) formatted as styled cards with:
       - Background color #E8F3E8, border-radius 14px, padding 16px, margin-bottom 14px, dark green text (#1E3A2F).
       - Bold header with the vibe badge, bullet points of exact dining hall items and their stations, and a warm 1-sentence note on why it fits their day.
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text.strip()

def send_email(recipient: str, meal_period: str, html_cards: str):
    resend_api_key = os.environ["RESEND_API_KEY"]

    full_html = f"""
    <html>
      <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #F6F9F6; padding: 20px; color: #1E3A2F;">
        <div style="max-width: 520px; margin: auto; background: #FFFFFF; border-radius: 20px; padding: 24px; border: 1px solid #D5E5D5;">
          <h2 style="margin-top: 0; color: #2E5A44;">🌿 What Should I Eat Today?</h2>
          <p style="font-size: 14px; color: #4A6B5C;">Here are your top personalized <strong>{meal_period}</strong> combinations at MHC Dining Commons:</p>
          {html_cards}
          <p style="font-size: 12px; color: #7A9688; text-align: center; margin-top: 20px;">
            Built for MHC • Powered by Python & Gemini
          </p>
        </div>
      </body>
    </html>
    """

    response = requests.post(
        "[https://api.resend.com/emails](https://api.resend.com/emails)",
        headers={
            "Authorization": f"Bearer {resend_api_key}",
            "Content-Type": "application/json",
        },
        json={
            "from": "WSIET Dining Agent <onboarding@resend.dev>",
            "to": [recipient],
            "subject": f"🥗 WSIET: Your {meal_period} Picks at Blanchard",
            "html": full_html,
        },
        timeout=15,
    )
    response.raise_for_status()

if __name__ == "__main__":
    meal_period = os.environ.get("MEAL_PERIOD", "Lunch")
    recipient_email = os.environ["RECIPIENT_EMAIL"]

    with open("preferences.json") as f:
        prefs = json.load(f)

    menu = get_mhc_menu(meal_period)
    if not menu:
        print(f"No menu items found for {meal_period} today.")
    else:
        cards_html = build_meal_recommendations(menu, prefs, meal_period)
        send_email(recipient_email, meal_period, cards_html)
        print(f"Sent {meal_period} email successfully via Resend!")
