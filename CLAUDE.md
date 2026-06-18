# CLAUDE.md — Coletor de dados da Graph API (Facebook Ads)

Projeto em Python que consulta a Graph API do Facebook (Marketing API) para
coletar dados de contas de anúncio, anúncios, campanhas e conjuntos de anúncios.

## Idioma

Responder ao usuário sempre em **português do Brasil**, mesmo que ele escreva
as perguntas em inglês.

## Estrutura

Arquivo principal: `main.py`, classe `GraphAPI`.

- `get_adaccounts()` — retorna a lista de IDs de contas de anúncio do usuário (`me?fields=adaccounts`).
- `get_ads(ad_acc, level="ad")` — insights de anúncios de uma conta.
- `get_campaign_status(ad_acc)` — nome/status das campanhas de uma conta.
- `get_adset_status(ad_acc)` — nome/status dos conjuntos de anúncios de uma conta.

Configuração via `.env` (carregado com `python-dotenv`): chave `fb_api_key`.
Ver `.env.example`. Versão da API: `v25.0`.

## Padrões e decisões

### Loop fora das funções
Cada função de coleta processa **uma** conta de anúncio recebida por parâmetro
(`ad_acc`). Quem chama busca a lista de contas **uma única vez** com
`get_adaccounts()` e itera por fora. Não chamar `get_adaccounts()` dentro de
cada função — isso refaz a mesma requisição à toa e aumenta risco de rate limit.

### Correlação por ID, nunca por índice
A Graph API **não garante a mesma ordem** da lista entre chamadas diferentes.
Para juntar dados vindos de funções distintas (ex.: insights x status), casar
sempre pelo **ID** da conta/campanha/anúncio — tipicamente com um `dict` indexado
pelo ID. Nunca assumir que `lista[0]` de uma chamada é o mesmo item de `lista[0]`
de outra. Indexar por posição só vale dentro da mesma lista, na mesma execução.

### Não inventar dados
Usar apenas os campos que a API realmente retorna (ver `api_fields`). Não
assumir a presença de campos opcionais sem checar (`actions`, `conversions`,
etc. podem não vir).

## Pendências conhecidas no código

- `get_campaign_status` e `get_adset_status`: `for i in self.get_adaccounts:`
  está sem os parênteses `()` — itera sobre o método, não sobre o resultado.
  Ao migrar pro loop externo, passam a usar o parâmetro `ad_acc` e o bug some.
- `get_ads`: checa a chave `"conversions"` mas grava em `"converions"` (typo);
  além disso `conversions` não está em `api_fields`.
- Bloco `__main__`: usa `self = GraphAPI(...)` como nome de variável — preferir
  `api` para não confundir com o `self` de método.
