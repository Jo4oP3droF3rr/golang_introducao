import requests
import pandas as pd
import json
from dotenv import load_dotenv
from os import getenv

load_dotenv()

class GraphAPI:
    def __init__(self, fb_api):
        self.baseurl = "https://graph.facebook.com/v25.0/"
        self.api_fields = ["account_name","ad_id","ad_name","adset_name","campaign_name","spend","impressions","reach","frequency","cpm","ctr","inline_link_clicks","cost_per_inline_link_click","actions","cost_per_action_type"]
        self.token = "&access_token=" + (fb_api or "")
        self.actions = "&action_breakdowns=action_type"
        self.janela_tempo = "&date_preset=last_30d"
        self.onlyactive = "&filtering=[{'field':'campaign.effective_status','operator':'IN','value':['ACTIVE']}]"
    
    def get_adaccounts(self):

        adaccounts=[]
        url = self.baseurl + "me?fields=adaccounts" 
        data = requests.get(url + self.token)
        data = json.loads(data._content.decode('utf-8'))
        for i in data["adaccounts"]["data"]:
            adaccounts.append(i["id"])
        return adaccounts
    

    def get_account_insights(self, ad_acc):
        # metricas agregadas de UMA conta inteira (nivel account)
        url = self.baseurl + ad_acc
        url += "/insights?level=account"
        url += "&fields=" + ",".join(self.api_fields)
        url += self.janela_tempo
        data = requests.get(url + self.token)
        data = json.loads(data._content.decode('utf-8'))
        rows = data.get("data", [])
        return rows[0] if rows else {}

    def get_account_budget(self, ad_acc):
        # Orcamento NAO vem nos insights. Aqui somamos o orcamento das campanhas
        # ATIVAS (CBO). Valores vem em centavos -> dividir por 100 pra virar reais.
        # OBS: campanhas em ABO trazem daily_budget null (o orcamento esta no
        # adset) e nao entram nesta soma. Pra cobrir ABO, buscar os adsets de
        # cada campanha sem daily_budget (1 request por campanha).
        url = self.baseurl + ad_acc
        url += "/campaigns?fields=daily_budget,lifetime_budget,effective_status"
        data = requests.get(url + self.token)
        data = json.loads(data._content.decode("utf-8"))

        daily = 0
        lifetime = 0
        for c in data.get("data", []):
            if c.get("effective_status") == "ACTIVE":
                daily += int(c.get("daily_budget") or 0)
                lifetime += int(c.get("lifetime_budget") or 0)
        return {"daily": daily / 100, "lifetime": lifetime / 100}  # centavos -> reais

    def get_campaigns(self, ad_acc, level = "campaign"):
        ads=[]
        for i in ad_acc:
            url = self.baseurl + i 
            url += "/insights?level=" + level
            url += "&fields=" + ",".join(self.api_fields)
            url += self.janela_tempo
            url += self.onlyactive
            url += self.actions
            data = requests.get(url + self.token)
            data = json.loads(data._content.decode('utf-8'))

            for i in data["data"]:
                 if "conversions" in i:
                      i["converions"] = float(i["conversions"][0]["value"])
            ads.append(data)
        return ads
    
    def get_ads(self, ad_acc, level = "ad"):
        ads=[]
        for i in ad_acc:
            url = self.baseurl + i 
            url += "/insights?level=" + level
            url += "&fields=" + ",".join(self.api_fields)
            url += self.janela_tempo
            url += self.onlyactive
            url += self.actions
            data = requests.get(url + self.token)
            data = json.loads(data._content.decode('utf-8'))

            for i in data["data"]:
                 if "conversions" in i:
                      i["converions"] = float(i["conversions"][0]["value"])
            ads.append(data)
        return ads
    
    def get_campaign_status(self, ad_acc):
        for i in ad_acc:
            url = self.baseurl + i 
            url += "/campaigns?fields=name,status, adset{name,id}"
            data = requests.get(url + self.token)
            data = json.loads(data._content.decode('utf-8'))

    def get_adset_status(self, ad_acc):
        for i in ad_acc:
            url = self.baseurl + i 
            url += "/adset?fields=name,status, adset{name,id}"
            data = requests.get(url + self.token)
            data = json.loads(data._content.decode('utf-8'))
    
    def get_data_overtime(self, ad_id):
        for i in ad_id:
            url = self.baseurl + ad_id
            url += "/insights?fields=" + ",".join(self.api.fields)
            url += "&date_preset=last_30d&time_increment=1"

if __name__ == "__main__":
    fb_api = getenv("fb_api_key")
    self = GraphAPI(fb_api)
    adaccounts =  self.get_adaccounts()
    for i in self.get_ads(adaccounts):
            print(i)


