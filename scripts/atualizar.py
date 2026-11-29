"""Busca dólar (Banco Central) e ações (brapi.dev), pede um relatório à IA
(Claude) e salva tudo em dados.json. Roda no GitHub Actions."""
import json, os, time, urllib.request, urllib.error, datetime as dt

NOMES = {"PETR4": "Petrobras", "VALE3": "Vale", "ITUB4": "Itaú Unibanco",
         "BBDC4": "Bradesco", "BBAS3": "Banco do Brasil", "WEGE3": "WEG",
         "ABEV3": "Ambev", "MGLU3": "Magazine Luiza", "RENT3": "Localiza",
         "SUZB3": "Suzano"}
MES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "painel-b3"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print("Erro HTTP", e.code, "em", url.split("?")[0])
        print(e.read().decode("utf-8", "ignore")[:500])
        raise


def dolar():
    hoje = dt.date.today()
    f = lambda d: d.strftime("%m-%d-%Y")
    url = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
           "CotacaoDolarPeriodo(dataInicial=@dataInicial,dataFinal=@dataFinal)"
           "?@dataInicial=%27" + f(hoje - dt.timedelta(days=12)) + "%27"
           "&@dataFinal=%27" + f(hoje) + "%27"
           "&$top=100&$format=json&$select=cotacaoVenda,dataHoraCotacao")
    por_dia = {x["dataHoraCotacao"][:10]: x["cotacaoVenda"] for x in get(url)["value"]}
    dias = sorted(por_dia)[-7:]
    return {"labels": [DIAS[dt.date.fromisoformat(d).weekday()] + " " + d[8:] for d in dias],
            "values": [por_dia[d] for d in dias]}


def acoes(token):
    lista = []
    for t, n in NOMES.items():
        try:
            q = get(f"https://brapi.dev/api/quote/{t}?range=ytd&interval=1mo&token={token}")["results"][0]
        except Exception as e:
            print("Falhou", t, e)
            continue
        p = q["regularMarketPrice"]
        a = {"t": t, "n": n, "p": p, "o": q.get("regularMarketPreviousClose") or p, "ytd": 0}
        h = q.get("historicalDataPrice") or []
        if len(h) > 1:
            base = h[0].get("open") or h[0]["close"]
            a["ytd"] = (p / base - 1) * 100
            a["ser"] = [(x["close"] / base - 1) * 100 for x in h]
            a["ser"][-1] = a["ytd"]
            a["lab"] = [MES[dt.datetime.fromtimestamp(x["date"]).month - 1] for x in h]
        lista.append(a)
        time.sleep(0.3)
    return lista


def resumo(ac, usd):
    linhas = [f"{a['t']} ({a['n']}): R$ {a['p']:.2f}, dia {(a['p']/a['o']-1)*100:+.2f}%, ano {a['ytd']:+.1f}%" for a in ac]
    v = usd["values"]
    linhas.append(f"Dólar PTAX: R$ {v[-1]:.3f} ({(v[-1]/v[0]-1)*100:+.2f}% na semana)")
    return "\n".join(linhas)


def relatorio_regras(ac):
    dia = sorted(ac, key=lambda a: a["p"] / a["o"])
    ano = sorted(ac, key=lambda a: a["ytd"])
    melhor, pior = ano[-1], ano[0]
    linhas = []
    linhas.append("- Maior alta do dia: " + dia[-1]["t"] + ". Maior baixa do dia: " + dia[0]["t"] + ".")
    linhas.append("- Melhor do ano: " + melhor["t"] + " (" + format(melhor["ytd"], "+.1f") + "%).")
    linhas.append("- Pior do ano: " + pior["t"] + " (" + format(pior["ytd"], "+.1f") + "%).")
    linhas.append("- Entenda o motivo de cada movimento antes de tirar conclusões. Conteúdo educativo, não é recomendação de investimento.")
    return "\n".join(linhas)


def relatorio_ia(ac, usd, chave):
    sistema = ("Você é um analista financeiro didático. Escreva em português do Brasil, para iniciantes. "
               "Nunca recomende comprar ou vender. Não invente notícias nem dados além dos fornecidos.")
    pedido = ("Com estes dados, escreva um relatório curto (até 130 palavras) com 4 linhas, "
              "cada uma começando com '- ': o que mais se destacou hoje, o que acompanhar nas melhores do ano, "
              "o que acompanhar nas piores do ano, e uma nota sobre o dólar. Texto puro, sem markdown.\n\n" + resumo(ac, usd))
    corpo = json.dumps({"model": "claude-sonnet-5-5", "max_tokens": 500, "system": sistema,
                        "messages": [{"role": "user", "content": pedido}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=corpo, headers={
        "x-api-key": chave, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["content"][0]["text"].strip()


def main():
    try:
        usd = dolar()
    except Exception as e:
        print("Dólar falhou, tentando usar o último valor salvo:", e)
        try:
            with open("dados.json", encoding="utf-8") as f:
                usd = json.load(f)["usd"]
        except Exception:
            raise SystemExit("Sem dados do dólar.")
    ac = acoes(os.environ.get("BRAPI_TOKEN", ""))
    if len(ac) < 5:
        raise SystemExit("Poucas ações recebidas; mantendo os dados antigos.")
    fonte, texto = "regras", None
    chave = os.environ.get("ANTHROPIC_API_KEY")
    if chave:
        try:
            texto, fonte = relatorio_ia(ac, usd, chave), "ia"
        except Exception as e:
            print("IA falhou, usando regras:", e)
    texto = texto or relatorio_regras(ac)
    dados = {"atualizado": dt.datetime.now(dt.timezone.utc).isoformat(), "usd": usd,
             "acoes": ac, "relatorio": texto, "fonte_relatorio": fonte}
    with open("dados.json", "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
    print("dados.json atualizado. Relatório por:", fonte)


if __name__ == "__main__":
    main()
