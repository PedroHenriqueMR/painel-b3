
import json
import os
import time
import urllib.request
import urllib.error
import datetime as dt


NOMES = {
    "PETR4": "Petrobras",
    "VALE3": "Vale",
    "ITUB4": "Itaú Unibanco",
    "BBDC4": "Bradesco",
    "BBAS3": "Banco do Brasil",
    "WEGE3": "WEG",
    "ABEV3": "Ambev",
    "MGLU3": "Magazine Luiza",
    "RENT3": "Localiza",
    "SUZB3": "Suzano"
}

MES = [
    "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
    "Jul", "Ago", "Set", "Out", "Nov", "Dez"
]

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def get(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "painel-b3"}
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)

    except urllib.error.HTTPError as e:
        print("Erro HTTP", e.code, "em", url.split("?")[0])
        print(e.read().decode("utf-8", "ignore")[:500])
        raise


# ==================================================
# COTAÇÃO DO DÓLAR - BANCO CENTRAL
# ==================================================

def dolar():

    hoje = dt.date.today()

    f = lambda d: d.strftime("%m-%d-%Y")

    data_inicial = f(hoje - dt.timedelta(days=12))
    data_final = f(hoje)

    url = (
        "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
        "CotacaoDolarPeriodo(dataInicial=@dataInicial,"
        "dataFinalCotacao=@dataFinalCotacao)"
        f"?@dataInicial='{data_inicial}'"
        f"&@dataFinalCotacao='{data_final}'"
        "&$top=100"
        "&$format=json"
        "&$select=cotacaoVenda,dataHoraCotacao"
    )

    resposta = get(url)

    por_dia = {}

    for x in resposta["value"]:
        data = x["dataHoraCotacao"][:10]
        por_dia[data] = x["cotacaoVenda"]

    dias = sorted(por_dia)[-7:]

    if not dias:
        raise ValueError("Banco Central não retornou cotações.")

    return {
        "labels": [
            DIAS[dt.date.fromisoformat(d).weekday()] + " " + d[8:]
            for d in dias
        ],
        "values": [por_dia[d] for d in dias]
    }


# ==================================================
# AÇÕES DA B3 - BRAPI
# ==================================================

def acoes(token):

    lista = []

    for ticker, nome in NOMES.items():

        try:

            url = (
                f"https://brapi.dev/api/quote/{ticker}"
                f"?range=ytd&interval=1mo&token={token}"
            )

            resposta = get(url)

            if not resposta.get("results"):
                print("Sem dados para", ticker)
                continue

            q = resposta["results"][0]

            preco = q["regularMarketPrice"]

            acao = {
                "t": ticker,
                "n": nome,
                "p": preco,
                "o": q.get("regularMarketPreviousClose") or preco,
                "ytd": 0
            }

            historico = q.get("historicalDataPrice") or []

            if len(historico) > 1:

                base = historico[0].get("open") or historico[0]["close"]

                if base:

                    acao["ytd"] = (preco / base - 1) * 100

                    acao["ser"] = [
                        (x["close"] / base - 1) * 100
                        for x in historico
                    ]

                    acao["ser"][-1] = acao["ytd"]

                    acao["lab"] = [
                        MES[dt.datetime.fromtimestamp(x["date"]).month - 1]
                        for x in historico
                    ]

            lista.append(acao)

            print(f"{ticker}: R$ {preco:.2f}")

        except Exception as e:

            print("Falhou", ticker, e)

        time.sleep(0.3)

    return lista


# ==================================================
# RESUMO DOS DADOS
# ==================================================

def resumo(ac, usd):

    linhas = []

    for a in ac:

        variacao_dia = (a["p"] / a["o"] - 1) * 100

        linhas.append(
            f"{a['t']} ({a['n']}): "
            f"R$ {a['p']:.2f}, "
            f"dia {variacao_dia:+.2f}%, "
            f"ano {a['ytd']:+.1f}%"
        )

    valores = usd["values"]

    if len(valores) > 1:

        variacao_dolar = (valores[-1] / valores[0] - 1) * 100

    else:

        variacao_dolar = 0

    linhas.append(
        f"Dólar PTAX: R$ {valores[-1]:.3f} "
        f"({variacao_dolar:+.2f}% no período)"
    )

    return "\n".join(linhas)


# ==================================================
# RELATÓRIO AUTOMÁTICO POR REGRAS
# ==================================================

def relatorio_regras(ac):

    if not ac:
        return "Não existem ações disponíveis para análise."

    dia = sorted(ac, key=lambda a: a["p"] / a["o"])
    ano = sorted(ac, key=lambda a: a["ytd"])

    melhor = ano[-1]
    pior = ano[0]

    linhas = []

    linhas.append(
        "- Maior alta do dia: " + dia[-1]["t"] +
        ". Maior baixa do dia: " + dia[0]["t"] + "."
    )

    linhas.append(
        "- Melhor do ano: " + melhor["t"] +
        " (" + format(melhor["ytd"], "+.1f") + "%)."
    )

    linhas.append(
        "- Pior do ano: " + pior["t"] +
        " (" + format(pior["ytd"], "+.1f") + "%)."
    )

    linhas.append(
        "- Analise os fundamentos e as notícias antes de tirar conclusões. "
        "Conteúdo educativo, não é recomendação de investimento."
    )

    return "\n".join(linhas)


# ==================================================
# RELATÓRIO POR INTELIGÊNCIA ARTIFICIAL - CLAUDE
# ==================================================

def relatorio_ia(ac, usd, chave):

    sistema = (
        "Você é um analista financeiro didático. "
        "Escreva em português do Brasil, para iniciantes. "
        "Nunca recomende comprar ou vender. "
        "Não invente notícias nem dados além dos fornecidos."
    )

    pedido = (
        "Com estes dados, escreva um relatório curto (até 130 palavras) "
        "com 4 linhas, cada uma começando com '- ': "
        "o que mais se destacou hoje, "
        "o que acompanhar nas melhores do ano, "
        "o que acompanhar nas piores do ano, "
        "e uma nota sobre o dólar. "
        "Texto puro, sem markdown.\n\n"
        + resumo(ac, usd)
    )

    corpo = json.dumps({
        "model": "claude-sonnet-5-5",
        "max_tokens": 500,
        "system": sistema,
        "messages": [
            {
                "role": "user",
                "content": pedido
            }
        ]
    }).encode()

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=corpo,
        headers={
            "x-api-key": chave,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
    )

    with urllib.request.urlopen(req, timeout=60) as r:

        resposta = json.load(r)

        return resposta["content"][0]["text"].strip()


# ==================================================
# EXECUÇÃO PRINCIPAL
# ==================================================

def main():

    print("Iniciando atualização do painel B3...")

    # 1. Buscar dólar

    try:

        usd = dolar()

        print("Cotação do dólar atualizada com sucesso.")

    except Exception as e:

        print("Dólar falhou:", e)
        print("Tentando utilizar o último valor salvo...")

        try:

            with open("dados.json", encoding="utf-8") as f:

                usd = json.load(f)["usd"]

            print("Último valor do dólar recuperado.")

        except Exception:

            raise SystemExit("Sem dados do dólar. Atualização cancelada.")

    # 2. Buscar ações

    token = os.environ.get("BRAPI_TOKEN", "")

    ac = acoes(token)

    if len(ac) < 5:

        raise SystemExit(
            "Poucas ações recebidas. "
            "Mantendo os dados antigos."
        )

    print(f"{len(ac)} ações recebidas.")

    # 3. Gerar relatório

    fonte = "regras"
    texto = None

    chave = os.environ.get("ANTHROPIC_API_KEY")

    if chave:

        try:

            texto = relatorio_ia(ac, usd, chave)

            fonte = "ia"

            print("Relatório gerado pela inteligência artificial.")

        except Exception as e:

            print("IA falhou, usando relatório automático:", e)

    if not texto:

        texto = relatorio_regras(ac)

    # 4. Salvar dados

    dados = {
        "atualizado": dt.datetime.now(
            dt.timezone.utc
        ).isoformat(),

        "usd": usd,

        "acoes": ac,

        "relatorio": texto,

        "fonte_relatorio": fonte
    }

    with open("dados.json", "w", encoding="utf-8") as f:

        json.dump(
            dados,
            f,
            ensure_ascii=False,
            indent=1
        )

    print("--------------------------------")
    print("dados.json atualizado com sucesso!")
    print("Relatório por:", fonte)
    print("--------------------------------")


if __name__ == "__main__":
    main()

