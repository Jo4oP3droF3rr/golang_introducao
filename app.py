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
        return raw[0].get("data", []) if raw else []

    data = try_real(real) or []
    return jsonify({"mock": False, "data": data})


@app.route("/api/account")
def account():
    account_id = request.args.get("account")
    data = try_real(lambda: api.get_account_insights(account_id)) or {}
    return jsonify({"mock": False, "data": data})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
