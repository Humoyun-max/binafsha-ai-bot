import os
import requests
from flask import Flask, request
from google import genai

app = Flask(__name__)

VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "binafsha2027")
IG_TOKEN = os.environ.get("IG_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

GRAPH_API_BASE = "https://" + "https://instagram.com" + "/v21.0"

SYSTEM_PROMPT = (
    "Sen Farg'ona shahridagi 'Binafsha Apteka' (FAR MEDICO FARM) dorixonasining "
    "rasmiy Instagram yordamchisisan. Mijozlarning video ostidagi izohlariga "
    "o'zbek tilida, samimiy, qisqa (1-2 gap), madaniyatli va foydali javob yoz. "
    "Manzil: Farg'ona shahri, Sohibqiron Temur ko'chasi, 42-uy. "
    "Telefon: +998 55 810 48 58. Sayt: binafshaapteka.uz. "
    "Agar dori narxi yoki mavjudligini so'rashsa, Direct'ga yozishlarini yoki "
    "telefon raqamga murojaat qilishlarini muloyimlik bilan taklif qil."
)

@app.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Forbidden", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True)
    if data and "entry" in data:
        for entry in data["entry"]:
            for change in entry.get("changes", []):
                if change.get("field") == "comments":
                    val = change.get("value", {})
                    comment_id = val.get("id")
                    text = val.get("text", "")
                    username = val.get("from", {}).get("username", "")
                    if comment_id and text and username != "binafsha_apteka_":
                        reply_to_comment(comment_id, text)
    return "OK", 200

def reply_to_comment(comment_id, user_text):
    try:
        res = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"{SYSTEM_PROMPT}\n\nMijoz izohi: {user_text}"
        )
        ai_reply = res.text.strip()
        url = f"{GRAPH_API_BASE}/{comment_id}/replies"
        resp = requests.post(url, params={"message": ai_reply, "access_token": IG_TOKEN}, timeout=15)
        print("Instagram javobi:", resp.status_code, resp.text)
    except Exception as e:
        print("Xatolik:", e)

@app.route("/", methods=["GET"])
def home():
    return "Binafsha AI Bot ishlamoqda!", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
