# CLAUDE.md — Dashboard de Facebook Ads (Graph API + IA)

Projeto em Python que consulta a Graph API do Facebook (Marketing API) para
coletar dados de contas de anúncio, anúncios, campanhas e conjuntos de anúncios,
e os exibe num dashboard web (Flask + HTML/CSS/JS puro). Inclui um recurso de
feedback automático gerado por IA (Gemini) sobre o desempenho das campanhas.

Guia de uso prático em `COMO_USAR.md`. Notas sobre o uso de IA no projeto em
`AI.md`.

## Idioma

Responder ao usuário sempre em **português do Brasil**, mesmo que ele escreva
as perguntas em inglês.

## Estrutura

### Camada de dados — `main.py`, classe `GraphAPI`

- `get_adaccounts()` — retorna a lista de IDs de contas de anúncio do usuário (`me?fields=adaccounts`).
- `get_account_insights(ad_acc)` — métricas agregadas de uma conta inteira (nível account).
- `get_account_budget(ad_acc)` — soma o `daily_budget`/`lifetime_budget` das campanhas
  ATIVAS de uma conta (centavos → reais). Orçamento NÃO vem dos insights; é campo de
  config de campaign/adset. Caveat: campanhas em ABO trazem `daily_budget` null (o orçamento
  está no adset) e não entram nessa soma.
- `get_campaigns(ad_acc, level="campaign")` — insights por campanha de uma conta.
- `get_ads(ad_acc, level="ad")` — insights de anúncios de uma conta.
- `get_campaign_status(ad_acc)` / `get_adset_status(ad_acc)` — nome/status (ainda não usados pelo web).

### Camada web — `app.py` (Flask)

Serve o dashboard e expõe a API interna consumida pelo frontend:

- `GET /` — entrega `dashboard.html`.
- `GET /api/adaccounts` — contas com nome (pro dropdown).
- `GET /api/campaigns?account=<id>` — insights das campanhas + objetivo/status (juntados PELO NOME).
- `GET /api/account?account=<id>` — insights da conta inteira + `daily_budget` (via `get_account_budget`).
- `GET /api/budget?campaign=<id>` — orçamento diário real de UMA campanha (soma os adsets; 1 request).
- `POST /api/feedback` — gera o feedback de IA (ver seção própria).

`try_real(fn)` envolve toda chamada externa: se a API falhar (token expirado, rate
limit), devolve `None` em vez de quebrar a página.

### Frontend — `dashboard.html`, `static/dashboard.js`, `static/styles.css`

HTML/CSS/JS puro (sem framework). Chart.js via CDN para o gráfico comparativo.
O `dashboard.js` guarda o estado da seleção (`state`) e renderiza cards de métricas,
gráfico e os cards de feedback da IA.

Configuração via `.env` (carregado com `python-dotenv`): `fb_api_key` (Facebook) e
`gemini_api_key` (Google Gemini). Ver `.env.example`. Versão da Graph API: `v25.0`.

### Janela de tempo

`self.janela_tempo = "&date_preset=last_30d"` em `main.py`. Vale para insights de conta
e de campanha. Foi trocado de 7 para 30 dias para bater com o painel da Meta — ao comparar
números, conferir que o período no Ads Manager é o mesmo (e atenção ao fuso da conta).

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

## Feedback de IA (Gemini)

O endpoint `POST /api/feedback` recebe o contexto da seleção (escopo, conta,
campanha, objetivo, métricas) e pede uma análise ao Gemini (`gemini-2.5-flash`).

### Um prompt, três blocos

Decisão importante: **uma única chamada** ao Gemini por análise (custo e rate
limit). O prompt pede a resposta em três blocos rotulados, nesta ordem exata:

```
ATENCAO: <ponto de atenção>
RECOMENDACAO: <recomendação prática>
JUSTIFICATIVA: <por que o ponto de atenção foi levantado, com base nas métricas>
```

`parse_feedback()` separa pelos rótulos (regex que aceita com ou sem acento),
**casando pelo rótulo, nunca pela posição** — mesma filosofia da correlação por ID.
Se a IA não seguir o formato, o texto inteiro cai no campo `awareness` (nada se perde).

### Caso "tudo certo"

Se não houver ponto de atenção relevante, o prompt manda a IA responder apenas
`TUDO_OK`. O backend detecta isso e retorna `{ok: true, all_ok: true}`; o frontend
mostra um único card verde "Tudo certo" em vez dos cards de atenção/recomendação.

### Cards no frontend

Renderizados abaixo das métricas (não em painel flutuante), disparados pelo botão
flutuante de IA:
- Card **Atenção** (âmbar, clicável): expande e revela a **justificativa**.
- Card **Recomendação** (verde).
- Card **Tudo certo** (verde vivo) no caso `all_ok`.

### Cache por seleção

`feedbackCache` (em memória, no `dashboard.js`) guarda o feedback já gerado, com
chave `escopo + conta + id_campanha` (`feedbackKey()`). Ao trocar de campanha/conta/
escopo: se há cache, mostra na hora; senão, esconde o bloco (não vaza o feedback da
seleção anterior). Só chama o Gemini quando a seleção é nova. O cache zera no refresh
da página.

## Card de orçamento

- **Conta inteira:** `get_account_budget` soma campanhas (CBO). Injeta `daily_budget`
  nas métricas em `/api/account`.
- **Campanha:** ao selecionar, o frontend chama `/api/budget?campaign=<id>` (1 request),
  que soma os adsets (cobre ABO). Mostra `...` enquanto carrega e `-` quando não há valor.
- Possível divergência entre a soma da conta (só CBO) e a soma campanha a campanha
  (CBO + ABO) se houver campanhas em ABO. Caveat conhecido, ainda não alinhado.

## Pendências conhecidas no código

- `get_campaign_status` e `get_adset_status`: `for i in self.get_adaccounts:`
  está sem os parênteses `()` — itera sobre o método, não sobre o resultado.
  Ao migrar pro loop externo, passam a usar o parâmetro `ad_acc` e o bug some.
- `get_ads`: checa a chave `"conversions"` mas grava em `"converions"` (typo);
  além disso `conversions` não está em `api_fields`.
- Bloco `__main__`: usa `self = GraphAPI(...)` como nome de variável — preferir
  `api` para não confundir com o `self` de método.
- **Cost per result**: pedido, ainda não implementado. "Resultado" no Facebook é
  dinâmico (depende do objetivo); a API devolve `actions` e `cost_per_action_type`
  (já em `api_fields`), não um "cost per result" pronto. Falta decidir o que conta
  como resultado (automático por objetivo, compras, leads, etc.) antes de codar.
- **Orçamento ABO na conta**: `get_account_budget` ignora campanhas em ABO (ver
  seção "Card de orçamento").
