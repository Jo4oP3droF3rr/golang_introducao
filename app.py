from flask import Flask, jsonify, send_file, request
from os import getenv
from dotenv import load_dotenv
import requests
import json

from main import GraphAPI

load_dotenv()

app = Flask(__name__)
api = GraphAPI(getenv("fb_api_key"))


def try_real(fn):
    """Roda a chamada real; se falhar (token expirado etc.) devolve None."""
    try:
        return fn()
    except Exception as e:
        print("[Graph API indisponivel]", e)
        return None


def fetch_accounts_with_names():
    """Contas com nome (id -> nome) para o dropdown."""
    url = api.baseurl + "me?fields=adaccounts{name,account_id}" + api.token
    data = json.loads(requests.get(url)._content.decode("utf-8"))
    rows = data["adaccounts"]["data"]
    return [{"id": a["id"], "name": a.get("name", a["id"])} for a in rows]


def fetch_campaign_meta(account):
    """Mapa nome_da_campanha -> {objective, status, id} (config, nao insights)."""
    url = api.baseurl + account + "/campaigns?fields=name,status,objective" + api.token
    data = json.loads(requests.get(url)._content.decode("utf-8"))
    meta = {}
    for c in data.get("data", []):
        meta[c.get("name", "")] = {
            "objective": c.get("objective", ""),
            "status": c.get("status", ""),
            "id": c.get("id", ""),
        }
    return meta


def fetch_campaign_budget(campaign_id):
    """Orcamento diario da campanha (em reais). Soma os adsets (caso ABO)."""
    url = api.baseurl + campaign_id + "/adsets?fields=daily_budget,lifetime_budget" + api.token
    data = json.loads(requests.get(url)._content.decode("utf-8"))
    daily = sum(int(a.get("daily_budget") or 0) for a in data.get("data", []))
    lifetime = sum(int(a.get("lifetime_budget") or 0) for a in data.get("data", []))
    return {"daily": daily / 100, "lifetime": lifetime / 100}  # centavos -> reais


GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"


def gemini_feedback(prompt):
    key = getenv("gemini_api_key") or ""
    r = requests.post(
        GEMINI_URL + "?key=" + key,
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=30,
    )
    data = r.json()
    if "candidates" not in data:
        raise RuntimeError(data.get("error", {}).get("message", "erro Gemini"))
    return data["candidates"][0]["content"]["parts"][0]["text"]


@app.route("/")
def index():
    return send_file("dashboard.html")


@app.route("/api/adaccounts")
def adaccounts():
    data = try_real(fetch_accounts_with_names) or []
    return jsonify({"mock": False, "data": data})


@app.route("/api/campaigns")
def campaigns():
    account = request.args.get("account")

    def real():
        raw = api.get_campaigns([account])   # get_campaigns espera uma lista
        rows = raw[0].get("data", []) if raw else []
        meta = try_real(lambda: fetch_campaign_meta(account)) or {}
        for r in rows:                       # junta objetivo/status PELO NOME
            m = meta.get(r.get("campaign_name", ""), {})
            r["objective"] = m.get("objective", "")
            r["status"] = m.get("status", "")
            r["campaign_id"] = m.get("id", "")
        return rows

    data = try_real(real) or []
    return jsonify({"mock": False, "data": data})


@app.route("/api/account")
def account():
    account_id = request.args.get("account")
    data = try_real(lambda: api.get_account_insights(account_id)) or {}
    return jsonify({"mock": False, "data": data})


@app.route("/api/feedback", methods=["POST"])
def feedback():
    ctx = request.get_json(force=True) or {}
    scope = ctx.get("scope", "account")
    account_name = ctx.get("account_name", "")
    campaign_name = ctx.get("campaign_name", "")
    campaign_id = ctx.get("campaign_id", "")
    objective = ctx.get("objective", "")
    metrics = ctx.get("metrics", {})

    # orcamento so faz sentido pra uma campanha especifica
    budget_txt = ""
    if scope == "campaign" and campaign_id:
        b = try_real(lambda: fetch_campaign_budget(campaign_id))
        if b and b.get("daily"):
            budget_txt = f"Orcamento diario (soma dos conjuntos): R$ {b['daily']:.2f}\n"

    alvo = (f'a campanha "{campaign_name}"' if scope == "campaign"
            else f'a conta "{account_name}" (todas as campanhas ativas)')
    obj_txt = f"Objetivo: {objective}\n" if objective else ""
    linhas = "\n".join(f"- {k}: {v}" for k, v in metrics.items())

    prompt = (
        "Voce e um analista de trafego pago (Facebook Ads) experiente.\n"
        f"Avalie o desempenho de {alvo} com base nos dados dos ultimos 7 dias.\n"
        f"{obj_txt}{budget_txt}"
        "Metricas:\n" + linhas + "\n\n"
        "Em portugues do Brasil, escreva um feedback curto (3 a 4 frases): "
        "diga se esta indo bem, destaque 1 ponto forte e 1 ponto de atencao, "
        "e termine com uma recomendacao pratica. Tom direto e profissional, sem emojis."
    )

    text = try_real(lambda: gemini_feedback(prompt))
    if text is None:
        return jsonify({"ok": False,
                        "text": "Nao consegui gerar o feedback agora (limite ou erro da API Gemini). Tente de novo em instantes."})
    return jsonify({"ok": True, "text": text})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
