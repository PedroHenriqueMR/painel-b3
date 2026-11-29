"""Painel B3: busca dólar (Banco Central), ações (brapi.dev), dividendos,
criptomoedas e relatório por IA (opcional). Salva tudo em dados.json.
Roda automaticamente no GitHub Actions."""
import json
import os
import time
import urllib.request
import urllib.error
import datetime as dt


# ==================================================
# CONFIGURAÇÕES
# ==================================================

NOMES = {
    "PETR4": "Petrobras", "VALE3": "Vale", "ITUB4": "Itaú Unibanco",
    "BBDC4": "Bradesco", "BBAS3": "Banco do Brasil", "WEGE3": "WEG",
    "ABEV3": "Ambev", "MGLU3": "Magazine Luiza", "RENT3": "Localiza",
    "SUZB3": "Suzano",
}

# sigla: (id no CoinGecko, nome)
CRIPTOS = {
    "BTC": ("bitcoin", "Bitcoin"), "ETH": ("ethereum", "Ethereum"),
    "SOL": ("solana", "Solana"), "BNB": ("binancecoin", "BNB"),
    "XRP": ("ripple", "XRP"), "ADA": ("cardano", "Cardano"),
    "DOGE": ("dogecoin", "Dogecoin"), "AVAX": ("avalanche-2", "Avalanche"),
    "LINK": ("chainlink", "Chainlink"), "LTC": ("litecoin", "Litecoin"),
}

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
PERIODO_ACOES = "3mo"

# Dividendos podem não estar no plano gratuito da brapi.
# Se a brapi recusar, o script desliga esta opção sozinho.
USAR_DIVIDENDOS = True


# ==================================================
# REQUISIÇÕES HTTP
# ==================================================

def get(url, headers=None):
    cab = {"User-Agent": "painel-b3"}
    cab.update(headers or {})
    req = urllib.request.Request(url, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print("Erro HTTP", e.code, "em", url.split("?")[0])
        print(e.read().decode("utf-8", "ignore")[:300])
        raise


def rotulo(d):
    """Converte data (segundos, milissegundos ou texto ISO) em dd/mm."""
    if isinstance(d, (int, float)):
        if d > 1e11:
            d = d / 1000
        return dt.datetime.fromtimestamp(d, tz=dt.timezone.utc).strftime("%d/%m")
    return f"{str(d)[8:10]}/{str(d)[5:7]}"


def carregar_antigo():
    try:
        with open("dados.json", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


# ==================================================
# DÓLAR - BANCO CENTRAL
# ==================================================

def dolar():
    hoje = dt.date.today()
    data_inicial = (hoje - dt.timedelta(days=20)).strftime("%m-%d-%Y")
    data_final = hoje.strftime("%m-%d-%Y")
    url = (
        "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
        "CotacaoDolarPeriodo(dataInicial=@dataInicial,"
        "dataFinalCotacao=@dataFinalCotacao)"
        f"?@dataInicial='{data_inicial}'"
        f"&@dataFinalCotacao='{data_final}'"
        "&$top=100&$format=json&$select=cotacaoVenda,dataHoraCotacao"
    )
    por_dia = {}
    for item in get(url)["value"]:
        por_dia[item["dataHoraCotacao"][:10]] = item["cotacaoVenda"]
    dias = sorted(por_dia)[-7:]
    if not dias:
        raise ValueError("Banco Central não retornou cotações.")
    return {
        "labels": [DIAS[dt.date.fromisoformat(d).weekday()] + " " + d[8:] for d in dias],
        "values": [por_dia[d] for d in dias],
    }


# ==================================================
# AÇÕES E DIVIDENDOS - BRAPI
# ==================================================

def proventos(q):
    """Lista de dividendos/JCP pagos nos últimos 12 meses (se vierem na resposta)."""
    dados = q.get("dividendsData") or {}
    limite = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    lista = []
    for p in dados.get("cashDividends") or []:
        data, valor = p.get("paymentDate"), p.get("rate")
        if not data or valor is None or data[:10] < limite:
            continue
        tipo = "JCP" if "JCP" in (p.get("label") or "").upper() else "Dividendo"
        lista.append({"tipo": tipo, "data": data, "valor": valor})
    return sorted(lista, key=lambda x: x["data"], reverse=True)


def consultar_acao(ticker, token):
    global USAR_DIVIDENDOS
    base = (f"https://brapi.dev/api/quote/{ticker}"
            f"?range={PERIODO_ACOES}&interval=1d&token={token}")
    if USAR_DIVIDENDOS:
        try:
            return get(base + "&dividends=true")
        except urllib.error.HTTPError:
            print("Dividendos indisponíveis neste plano; seguindo sem eles.")
            USAR_DIVIDENDOS = False
    return get(base)


def acoes(token):
    lista = []
    for ticker, nome in NOMES.items():
        try:
            resposta = consultar_acao(ticker, token)
            if not resposta.get("results"):
                print("Sem dados para", ticker)
                continue
            q = resposta["results"][0]
            preco = q["regularMarketPrice"]
            anterior = q.get("regularMarketPreviousClose") or preco
            var_dia = (preco / anterior - 1) * 100 if anterior else 0
            acao = {
                "t": ticker, "n": nome, "p": preco, "o": anterior,
                "variacao_dia": var_dia, "variacao_3m": 0,
                "ser": [], "lab": [], "historico_disponivel": False,
                "logo": q.get("logourl"),
                "pagamentos": proventos(q),
            }
            historico = sorted(q.get("historicalDataPrice") or [], key=lambda x: x["date"])
            historico = [x for x in historico if x.get("close") and x["close"] > 0]
            if len(historico) > 1:
                base = historico[0]["close"]
                var_3m = (preco / base - 1) * 100
                serie = [(x["close"] / base - 1) * 100 for x in historico]
                labels = [rotulo(x["date"]) for x in historico]
                hoje = dt.datetime.now(dt.timezone.utc).strftime("%d/%m")
                if labels[-1] == hoje:
                    serie[-1] = var_3m
                else:
                    serie.append(var_3m)
                    labels.append(hoje)
                acao.update({"variacao_3m": var_3m, "ser": serie, "lab": labels,
                             "historico_disponivel": True})
            lista.append(acao)
            print(f"{ticker}: R$ {preco:.2f} | dia {var_dia:+.2f}% | "
                  f"3m {acao['variacao_3m']:+.2f}% | proventos: {len(acao['pagamentos'])}")
        except Exception as e:
            print("Falhou", ticker, e)
        time.sleep(0.3)
    return lista


# ==================================================
# CRIPTOMOEDAS - BRAPI (planos pagos) ou COINGECKO
# ==================================================

def montar_cripto(sigla, nome, preco, var24, logo, pontos):
    """pontos: lista de (data, preço) dos últimos 3 meses."""
    pontos = [(d, v) for d, v in pontos if v and v > 0]
    if len(pontos) < 2 or not preco:
        raise ValueError("histórico insuficiente para " + sigla)
    base = pontos[0][1]
    serie = [(v / base - 1) * 100 for _, v in pontos]
    labels = [rotulo(d) for d, _ in pontos]
    g3 = (preco / base - 1) * 100
    serie[-1] = g3
    return {"coin": sigla, "nome": nome, "p": preco, "v24": var24 or 0,
            "g3": g3, "ser": serie, "lab": labels, "logo": logo}


def cripto_brapi(token):
    url = ("https://brapi.dev/api/v2/crypto?coin=" + ",".join(CRIPTOS) +
           "&currency=BRL&range=3mo&interval=1d")
    lista = []
    for c in get(url, {"Authorization": "Bearer " + token}).get("coins", []):
        pontos = []
        for h in c.get("historicalDataPrice") or []:
            valor = h.get("close") if h.get("close") is not None else h.get("price")
            pontos.append((h.get("date") or h.get("time"), valor))
        try:
            lista.append(montar_cripto(c["coin"], c.get("coinName", c["coin"]),
                                       c["regularMarketPrice"], c.get("regularMarketChangePercent"),
                                       c.get("coinImageUrl"), pontos))
        except Exception as e:
            print("Cripto ignorada:", e)
    if len(lista) < 5:
        raise ValueError("brapi devolveu poucas criptomoedas")
    return lista


def cripto_coingecko():
    ids = ",".join(v[0] for v in CRIPTOS.values())
    mercado = get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=brl"
                  f"&ids={ids}&price_change_percentage=24h")
    por_id = {m["id"]: m for m in mercado}
    lista = []
    for sigla, (cid, nome) in CRIPTOS.items():
        m = por_id.get(cid)
        if not m:
            continue
        try:
            time.sleep(2.5)  # a API gratuita tem limite de requisições por minuto
            hist = get(f"https://api.coingecko.com/api/v3/coins/{cid}/market_chart"
                       "?vs_currency=brl&days=90&interval=daily")["prices"]
            lista.append(montar_cripto(sigla, nome, m["current_price"],
                                       m.get("price_change_percentage_24h"), m.get("image"),
                                       [(t, v) for t, v in hist]))
        except Exception as e:
            print("Cripto ignorada:", sigla, e)
    if len(lista) < 5:
        raise ValueError("CoinGecko devolveu poucas criptomoedas")
    return lista


def cripto(token):
    for nome, funcao in (("brapi", lambda: cripto_brapi(token)), ("CoinGecko", cripto_coingecko)):
        try:
            lista = funcao()
            print(f"Criptomoedas obtidas pela fonte: {nome} ({len(lista)})")
            return lista
        except Exception as e:
            print(f"Cripto via {nome} indisponível:", e)
    return []


# ==================================================
# RANKING, RESUMO E RELATÓRIOS
# ==================================================

def ranking(ac):
    com_hist = [a for a in ac if a["historico_disponivel"]]
    por_dia = sorted(ac, key=lambda a: a["variacao_dia"])
    por_3m = sorted(com_hist, key=lambda a: a["variacao_3m"])
    return {
        "dia": {"melhores": por_dia[-5:][::-1], "piores": por_dia[:5]},
        "tres_meses": {"melhores": por_3m[-5:][::-1], "piores": por_3m[:5]},
    }


def rs(v):
    """Formata em reais: R$ 1.234,56"""
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pc(v):
    """Formata percentual: +1,27%"""
    return f"{v:+.2f}".replace(".", ",") + "%"


def resumo(ac, usd, cr):
    linhas = [f"{a['t']} ({a['n']}): {rs(a['p'])}, dia {pc(a['variacao_dia'])}, "
              f"últimos 3 meses {pc(a['variacao_3m'])}" for a in ac]
    v = usd["values"]
    var_usd = (v[-1] / v[0] - 1) * 100 if len(v) > 1 else 0
    linhas.append(f"Dólar PTAX: {rs(v[-1])} ({pc(var_usd)} no período)")
    for c in sorted(cr, key=lambda c: c["g3"], reverse=True)[:5]:
        linhas.append(f"Cripto {c['coin']}: {rs(c['p'])}, 24h {pc(c['v24'])}, 3 meses {pc(c['g3'])}")
    return "\n".join(linhas)


def relatorio_regras(ac, usd, cr):
    por_dia = sorted(ac, key=lambda a: a["variacao_dia"])
    por_3m = sorted([a for a in ac if a["historico_disponivel"]], key=lambda a: a["variacao_3m"])
    linhas = [f"- Maior alta do dia: {por_dia[-1]['t']} ({pc(por_dia[-1]['variacao_dia'])}). "
              f"Maior baixa: {por_dia[0]['t']} ({pc(por_dia[0]['variacao_dia'])})."]
    if por_3m:
        linhas.append(f"- Em 3 meses: melhor {por_3m[-1]['t']} ({pc(por_3m[-1]['variacao_3m'])}), "
                      f"pior {por_3m[0]['t']} ({pc(por_3m[0]['variacao_3m'])}).")
    v = usd["values"]
    var_usd = (v[-1] / v[0] - 1) * 100 if len(v) > 1 else 0
    linhas.append(f"- Dólar PTAX: {rs(v[-1])}, variação de {pc(var_usd)} no período.")
    if cr:
        topo = max(cr, key=lambda c: c["g3"])
        linhas.append(f"- Cripto com maior alta em 3 meses: {topo['coin']} ({pc(topo['g3'])}).")
    linhas.append("- Conteúdo educativo, não é recomendação de investimento.")
    return "\n".join(linhas)


def relatorio_ia(ac, usd, cr, chave):
    sistema = ("Você é um analista financeiro didático. Escreva em português do Brasil, "
               "para iniciantes. Nunca recomende comprar ou vender. Não invente notícias nem "
               "dados além dos fornecidos. Diferencie variação diária da dos últimos três meses.")
    pedido = ("Com os dados fornecidos, escreva um relatório curto com até 150 palavras e 5 linhas, "
              "cada uma começando com '- ': destaque do dia, melhores ações em 3 meses, piores ações "
              "em 3 meses, movimentação do dólar e destaque das criptomoedas (lembrando que são "
              "muito voláteis). Texto puro, sem markdown.\n\n" + resumo(ac, usd, cr))
    corpo = json.dumps({"model": "claude-sonnet-5-5", "max_tokens": 600, "system": sistema,
                        "messages": [{"role": "user", "content": pedido}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=corpo, headers={
        "x-api-key": chave, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["content"][0]["text"].strip()


# ==================================================
# EXECUÇÃO PRINCIPAL
# ==================================================

def main():
    print("Iniciando atualização do painel B3...")
    antigo = carregar_antigo()

    try:
        usd = dolar()
        print("Dólar atualizado.")
    except Exception as e:
        print("Dólar falhou:", e)
        if "usd" not in antigo:
            raise SystemExit("Sem dados do dólar. Atualização cancelada.")
        usd = antigo["usd"]

    token = os.environ.get("BRAPI_TOKEN", "")
    ac = acoes(token)
    if len(ac) < 5:
        raise SystemExit("Poucas ações recebidas. Mantendo os dados antigos.")

    cr = cripto(token) or antigo.get("cripto", [])

    fonte, texto = "regras", None
    chave = os.environ.get("ANTHROPIC_API_KEY")
    if chave:
        try:
            texto, fonte = relatorio_ia(ac, usd, cr, chave), "ia"
        except Exception as e:
            print("IA falhou, usando regras automáticas:", e)
    texto = texto or relatorio_regras(ac, usd, cr)

    dados = {
        "atualizado": dt.datetime.now(dt.timezone.utc).isoformat(),
        "periodo_acoes": PERIODO_ACOES,
        "usd": usd, "acoes": ac, "cripto": cr,
        "ranking": ranking(ac),
        "relatorio": texto, "fonte_relatorio": fonte,
    }
    with open("dados.json", "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

    print("-" * 34)
    print("PAINEL B3 ATUALIZADO COM SUCESSO!")
    print("Ações:", len(ac), "| Criptomoedas:", len(cr), "| Relatório por:", fonte)
    print("Proventos incluídos:", sum(len(a["pagamentos"]) for a in ac))
    print("-" * 34)


if __name__ == "__main__":
    main()
