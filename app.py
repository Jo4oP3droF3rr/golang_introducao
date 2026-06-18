from flask import Flask, jsonify, send_file, request
from os import getenv
from dotenv import load_dotenv
import requests
import json
import re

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


# rotulos que a IA usa pra separar a resposta em blocos (sem acento pra casar facil)
SECTION_PATTERNS = {
    "awareness": r"ATEN[CCÇ][AAÃ]O",
    "recommendation": r"RECOMENDA[CCÇ][AAÃ]O",
    "justification": r"JUSTIFICATIVA",
}


def parse_feedback(text):
    """Separa a resposta da IA nos 3 blocos pelos rotulos. Casa pelo rotulo,
    nunca pela ordem/posicao do texto."""
    out = {"awareness": "", "recommendation": "", "justification": ""}
    markers = []
    for field, pat in SECTION_PATTERNS.items():
        m = re.search(pat + r"\s*:", text, re.IGNORECASE)
        if m:
            markers.append((m.start(), m.end(), field))
    if not markers:
        # IA nao seguiu o formato: joga tudo no card de atencao pra nao perder
        out["awareness"] = text.strip()
        return out
    markers.sort(key=lambda x: x[0])
    for i, (_, end, field) in enumerate(markers):
        nxt = markers[i + 1][0] if i + 1 < len(markers) else len(text)
        out[field] = text[end:nxt].strip()
    return out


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
    # orcamento nao vem nos insights: buscado a parte (metodo na GraphAPI)
    budget = try_real(lambda: api.get_account_budget(account_id))
    if budget and budget.get("daily"):
        data["daily_budget"] = f"{budget['daily']:.2f}"
    return jsonify({"mock": False, "data": data})


@app.route("/api/budget")
def budget():
    # orcamento real de UMA campanha (soma dos adsets). 1 request por chamada.
    campaign_id = request.args.get("campaign")
    data = try_real(lambda: fetch_campaign_budget(campaign_id)) or {}
    return jsonify({"data": data})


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
        f"Avalie o desempenho de {alvo} com base nos dados dos ultimos 30 dias.\n"
        f"{obj_txt}{budget_txt}"
        "Metricas:\n" + linhas + "\n\n"
        "Se o desempenho estiver saudavel e NAO houver nenhum ponto de atencao "
        "relevante, responda APENAS com a palavra TUDO_OK (em maiusculas, sozinha, "
        "sem mais nada e sem os blocos abaixo).\n\n"
        "Caso contrario, responda em portugues do Brasil, em exatamente tres "
        "blocos, cada um comecando com o rotulo em maiusculas seguido de dois "
        "pontos, nesta ordem e neste formato exato:\n\n"
        "ATENCAO: <um paragrafo, 1 a 2 frases, com o principal ponto de atencao "
        "ou alerta sobre o desempenho>\n"
        "RECOMENDACAO: <um paragrafo, 1 a 2 frases, com uma recomendacao pratica "
        "e acionavel para melhorar>\n"
        "JUSTIFICATIVA: <um paragrafo, 1 a 2 frases, explicando com base nas "
        "metricas acima por que aquele ponto de atencao foi levantado>\n\n"
        "Tom direto e profissional. Nao use markdown, nao use emojis e nao "
        "escreva nada fora desses tres blocos."
    )

    text = try_real(lambda: gemini_feedback(prompt))
    if text is None:
        return jsonify({"ok": False,
                        "text": "Nao consegui gerar o feedback agora (limite ou erro da API Gemini). Tente de novo em instantes."})
    # IA sinalizou que esta tudo certo -> nao precisa de atencao/recomendacao
    if re.search(r"\bTUDO[_ ]?OK\b", text, re.IGNORECASE):
        return jsonify({"ok": True, "all_ok": True})

    sections = parse_feedback(text)
    return jsonify({"ok": True, "all_ok": False, **sections})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
