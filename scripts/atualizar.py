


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

PERIODO_ACOES = "3mo"


# ==================================================
# REQUISIÇÕES HTTP
# ==================================================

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
        "&$top=100"
        "&$format=json"
        "&$select=cotacaoVenda,dataHoraCotacao"
    )

    resposta = get(url)

    por_dia = {}

    for item in resposta["value"]:

        data = item["dataHoraCotacao"][:10]

        por_dia[data] = item["cotacaoVenda"]

    dias = sorted(por_dia)[-7:]

    if not dias:

        raise ValueError("Banco Central não retornou cotações.")

    valores = [por_dia[d] for d in dias]

    labels = [
        DIAS[dt.date.fromisoformat(d).weekday()] + " " + d[8:]
        for d in dias
    ]

    return {
        "labels": labels,
        "values": valores
    }


# ==================================================
# AÇÕES - BRAPI
# ==================================================

def acoes(token):

    lista = []

    for ticker, nome in NOMES.items():

        try:

            url = (
                f"https://brapi.dev/api/quote/{ticker}"
                f"?range={PERIODO_ACOES}"
                f"&interval=1d"
                f"&token={token}"
            )

            resposta = get(url)

            if not resposta.get("results"):

                print("Sem dados para", ticker)
                continue

            q = resposta["results"][0]

            preco = q["regularMarketPrice"]

            fechamento_anterior = (
                q.get("regularMarketPreviousClose") or preco
            )

            variacao_dia = (
                (preco / fechamento_anterior - 1) * 100
                if fechamento_anterior else 0
            )

            acao = {
                "t": ticker,
                "n": nome,
                "p": preco,
                "o": fechamento_anterior,
                "variacao_dia": variacao_dia,
                "variacao_3m": 0,
                "ser": [],
                "lab": [],
                "historico_disponivel": False
            }

            # Histórico dos últimos três meses

            historico = q.get("historicalDataPrice") or []

            historico = sorted(
                historico,
                key=lambda x: x["date"]
            )

            historico = [
                x for x in historico
                if x.get("close") is not None
                and x.get("close") > 0
            ]

            if len(historico) > 1:

                base = historico[0]["close"]

                variacao_3m = (preco / base - 1) * 100

                serie = [
                    (x["close"] / base - 1) * 100
                    for x in historico
                ]

                labels = [
                    dt.datetime.fromtimestamp(
                        x["date"],
                        tz=dt.timezone.utc
                    ).strftime("%d/%m")
                    for x in historico
                ]

                # Atualiza o último ponto com a cotação atual

                hoje = dt.datetime.now(
                    dt.timezone.utc
                ).strftime("%d/%m")

                if labels[-1] == hoje:

                    serie[-1] = variacao_3m

                else:

                    serie.append(variacao_3m)
                    labels.append(hoje)

                acao.update({
                    "variacao_3m": variacao_3m,
                    "ser": serie,
                    "lab": labels,
                    "historico_disponivel": True
                })

            lista.append(acao)

            print(
                f"{ticker}: R$ {preco:.2f} | "
                f"Dia: {variacao_dia:+.2f}% | "
                f"3 meses: {acao['variacao_3m']:+.2f}%"
            )

        except Exception as e:

            print("Falhou", ticker, e)

        time.sleep(0.3)

    return lista


# ==================================================
# RANKING DAS AÇÕES
# ==================================================

def ranking(ac):

    disponiveis = [
        a for a in ac
        if a["historico_disponivel"]
    ]

    por_dia = sorted(
        ac,
        key=lambda a: a["variacao_dia"]
    )

    por_periodo = sorted(
        disponiveis,
        key=lambda a: a["variacao_3m"]
    )

    return {

        "dia": {
            "melhores": por_dia[-5:][::-1],
            "piores": por_dia[:5]
        },

        "tres_meses": {
            "melhores": por_periodo[-5:][::-1],
            "piores": por_periodo[:5]
        }

    }


# ==================================================
# RESUMO PARA A INTELIGÊNCIA ARTIFICIAL
# ==================================================

def resumo(ac, usd):

    linhas = []

    for a in ac:

        linhas.append(
            f"{a['t']} ({a['n']}): "
            f"R$ {a['p']:.2f}, "
            f"dia {a['variacao_dia']:+.2f}%, "
            f"últimos 3 meses {a['variacao_3m']:+.2f}%"
        )

    valores = usd["values"]

    if len(valores) > 1:

        variacao_dolar = (
            (valores[-1] / valores[0] - 1) * 100
        )

    else:

        variacao_dolar = 0

    linhas.append(
        f"Dólar PTAX: R$ {valores[-1]:.3f} "
        f"({variacao_dolar:+.2f}% no período)"
    )

    return "\n".join(linhas)


# ==================================================
# RELATÓRIO AUTOMÁTICO
# ==================================================

def relatorio_regras(ac, usd):

    if not ac:

        return "Não existem ações disponíveis para análise."

    por_dia = sorted(
        ac,
        key=lambda a: a["variacao_dia"]
    )

    por_periodo = sorted(
        [
            a for a in ac
            if a["historico_disponivel"]
        ],
        key=lambda a: a["variacao_3m"]
    )

    linhas = []

    linhas.append(
        "- Maior alta do dia: "
        f"{por_dia[-1]['t']} "
        f"({por_dia[-1]['variacao_dia']:+.2f}%). "
        f"Maior baixa: {por_dia[0]['t']} "
        f"({por_dia[0]['variacao_dia']:+.2f}%)."
    )

    if por_periodo:

        linhas.append(
            "- Melhor desempenho nos últimos 3 meses: "
            f"{por_periodo[-1]['t']} "
            f"({por_periodo[-1]['variacao_3m']:+.2f}%)."
        )

        linhas.append(
            "- Pior desempenho nos últimos 3 meses: "
            f"{por_periodo[0]['t']} "
            f"({por_periodo[0]['variacao_3m']:+.2f}%)."
        )

    else:

        linhas.append(
            "- Histórico de três meses indisponível."
        )

    valores = usd["values"]

    variacao_dolar = (
        (valores[-1] / valores[0] - 1) * 100
        if len(valores) > 1 else 0
    )

    linhas.append(
        f"- Dólar PTAX: R$ {valores[-1]:.3f}, "
        f"variação de {variacao_dolar:+.2f}% no período."
    )

    linhas.append(
        "- Conteúdo educativo, não é recomendação de investimento."
    )

    return "\n".join(linhas)


# ==================================================
# RELATÓRIO POR IA - CLAUDE
# ==================================================

def relatorio_ia(ac, usd, chave):

    sistema = (
        "Você é um analista financeiro didático. "
        "Escreva em português do Brasil, para iniciantes. "
        "Nunca recomende comprar ou vender ações. "
        "Não invente notícias nem dados além dos fornecidos. "
        "Diferencie claramente variação diária e variação dos últimos "
        "três meses. Nunca chame o período de três meses de anual."
    )

    pedido = (
        "Com os dados fornecidos, escreva um relatório curto "
        "com até 130 palavras e 4 linhas. "
        "Cada linha deve começar com '- '. "
        "Aborde: o destaque do dia, as melhores ações dos últimos "
        "três meses, as piores ações dos últimos três meses e "
        "a movimentação do dólar. "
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

            raise SystemExit(
                "Sem dados do dólar. Atualização cancelada."
            )

    # 2. Buscar ações

    token = os.environ.get("BRAPI_TOKEN", "")

    ac = acoes(token)

    if len(ac) < 5:

        raise SystemExit(
            "Poucas ações recebidas. "
            "Mantendo os dados antigos."
        )

    print(f"{len(ac)} ações recebidas.")

    # 3. Gerar ranking

    rankings = ranking(ac)

    print("Ranking das ações calculado.")

    # 4. Gerar relatório

    fonte = "regras"

    texto = None

    chave = os.environ.get("ANTHROPIC_API_KEY")

    if chave:

        try:

            texto = relatorio_ia(ac, usd, chave)

            fonte = "ia"

            print("Relatório gerado pelo Claude.")

        except Exception as e:

            print("IA falhou, utilizando regras automáticas:", e)

    if not texto:

        texto = relatorio_regras(ac, usd)

    # 5. Montar dados

    dados = {

        "atualizado": dt.datetime.now(
            dt.timezone.utc
        ).isoformat(),

        "periodo_acoes": PERIODO_ACOES,

        "usd": usd,

        "acoes": ac,

        "ranking": rankings,

        "relatorio": texto,

        "fonte_relatorio": fonte

    }

    # 6. Salvar JSON

    with open("dados.json", "w", encoding="utf-8") as f:

        json.dump(
            dados,
            f,
            ensure_ascii=False,
            indent=2
        )

    print("----------------------------------")
    print("PAINEL B3 ATUALIZADO COM SUCESSO!")
    print("----------------------------------")
    print("Ações recebidas:", len(ac))
    print("Período das ações: últimos 3 meses")
    print("Relatório gerado por:", fonte)
    print("Arquivo salvo: dados.json")
    print("----------------------------------")


if __name__ == "__main__":

    main()
