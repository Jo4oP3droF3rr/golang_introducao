# Como usar o dashboard

Guia rápido para rodar e usar o dashboard de Facebook Ads com feedback de IA.

## 1. Pré-requisitos

- Python 3.10+ instalado.
- Uma conta de anúncios no Facebook com um **token de acesso** da Graph API
  (Marketing API) com permissão de leitura de Ads (`ads_read`).
- Uma **chave da API do Google Gemini** (Google AI Studio) — só é necessária para
  o recurso de feedback de IA. O dashboard funciona sem ela (só não gera feedback).

## 2. Instalação

No terminal, dentro da pasta do projeto:

```bash
pip install flask requests python-dotenv pandas
```

## 3. Configuração (.env)

Crie um arquivo `.env` na raiz do projeto (use o `.env.example` como base):

```
fb_api_key = SEU_TOKEN_DO_FACEBOOK
gemini_api_key = SUA_CHAVE_DO_GEMINI
```

Observações:
- O token do Facebook **expira** (os de teste duram poucas horas). Quando expirar,
  o dashboard mostra um aviso e os dados não carregam — gere um token novo e troque
  no `.env`.
- A chave do Gemini tem **limite de uso gratuito**. O dashboard evita gastar à toa
  (ver "Feedback da IA" abaixo), mas se estourar o limite, o feedback falha
  temporariamente.

## 4. Rodar

```bash
python app.py
```

Depois abra no navegador: **http://127.0.0.1:5000**

Importante: abra pela URL acima (servidor Flask), **não** dando duplo-clique no
`dashboard.html`. Aberto como arquivo, ele não consegue falar com o backend.

Se você acabou de atualizar o código, dê um **hard refresh** (Ctrl+F5) para o
navegador não usar JS/CSS antigos em cache.

## 5. Usando o dashboard

1. **Conta de anúncio**: escolha a conta no seletor do topo.
2. **Visão**: alterne entre *Conta inteira* e *Campanha*.
   - Em *Campanha*, aparece um segundo seletor para escolher a campanha.
3. **Cards de métricas**: mostram gasto, impressões, alcance, frequência, CPM, CTR,
   cliques no link, custo por clique e **orçamento diário**.
   - Na conta inteira, o orçamento é a soma das campanhas ativas.
   - Na campanha, é o orçamento real daquela campanha (mostra `-` se não houver).
4. **Gráfico**: compara as campanhas pela métrica escolhida no seletor do gráfico.

Os números usam a janela dos **últimos 30 dias**. Para bater com o Ads Manager,
confira que lá o período também está em 30 dias.

## 6. Feedback da IA

1. Clique no **botão flutuante** (canto inferior direito).
2. A IA analisa a seleção atual (conta ou campanha) e mostra, abaixo das métricas:
   - Card **Atenção** (amarelo): o principal ponto de atenção. **Clique nele** para
     abrir a *justificativa* (por que aquilo é um ponto de atenção).
   - Card **Recomendação** (verde): o que fazer na prática.
   - Ou um único card **Tudo certo** (verde), quando não há problemas relevantes.

Economia de requisições:
- O feedback fica **em cache por seleção**. Se você já analisou uma campanha e
  voltar a ela, o resultado reaparece **sem** nova chamada à IA.
- Ao trocar de campanha sem ter analisado a nova, o bloco de feedback some (não
  mostra o da campanha anterior).
- O cache é zerado ao recarregar a página (cada seleção será analisada uma vez por
  sessão).

## 7. Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Aviso "token expirado" / sem dados | Token do Facebook venceu | Gerar token novo e atualizar o `.env` |
| Feedback não aparece / dá erro | Chave do Gemini ausente ou limite atingido | Conferir `gemini_api_key`; aguardar e tentar de novo |
| Números diferentes do Ads Manager | Período ou fuso diferentes | Igualar o período (30 dias) no Ads Manager |
| Mudei o código e nada mudou na tela | Cache do navegador | Hard refresh (Ctrl+F5) |
| Página não carrega nada | Abriu o `.html` direto | Abrir por http://127.0.0.1:5000 |
