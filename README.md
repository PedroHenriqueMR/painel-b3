# Painel B3 – Bolsa, Dólar e Cripto

Painel didático com a bolsa brasileira (B3), o dólar e as criptomoedas, com atualização automática, relatório curto e telas de carregamento animadas. Feito com ajuda de IA (Claude) como projeto de estudo.

**Site:** https://pedrohenriquemr.github.io/painel-b3/

## O que tem

**📈 Painel**
- Maiores altas e maiores baixas entre 10 empresas
- Tabela das ações com ícone, preço, variação do dia e de 3 meses
- Dólar na semana, com gráfico em linha e valores ao passar o mouse
- Gráficos das 5 melhores e das 5 piores ações em 3 meses
- Relatório curto sobre o que acompanhar (escrito por IA quando há chave configurada)

**💰 Dividendos**
- As 5 ações com maior alta em 3 meses
- Dividendos pagos no período, yield de 3 meses e retorno total (valorização + yield)
- Lista de pagamentos recentes, separando Dividendo e JCP

**₿ Cripto**
- As 5 criptomoedas com maior valorização em 3 meses
- Preço em reais, variação de 24 h e gráfico em linha dos últimos 3 meses

**Extras**
- Modo claro e modo escuro
- Idiomas: Português (Brasil) e English
- Valores sempre no formato `R$ 123,00`
- Telas de loading: moeda girando (abertura e volta ao painel), moeda caindo na carteira (dividendos) e raio (cripto)

## Como funciona

```
Banco Central ─┐
brapi.dev ─────┤
CoinGecko ─────┼─► scripts/atualizar.py (GitHub Actions) ─► dados.json ─► index.html
Claude (IA) ───┘        a cada 30 min, em dias úteis
```

1. `.github/workflows/atualizar.yml` roda o script automaticamente (de segunda a sexta, a cada 30 minutos no horário comercial) ou manualmente em *Actions → Atualizar dados → Run workflow*.
2. `scripts/atualizar.py` busca os dados, gera o relatório e salva o `dados.json`.
3. `index.html` lê o `dados.json`. Se o arquivo não existir, o site usa valores **simulados** e avisa no topo.

## Estrutura

| Arquivo | Função |
|---|---|
| `index.html` | O site (página única, sem dependências externas) |
| `scripts/atualizar.py` | Busca dados e gera o `dados.json` |
| `.github/workflows/atualizar.yml` | Agendamento da automação |
| `dados.json` | Gerado automaticamente |
| `PROMPT.md` | Histórico dos prompts usados com a IA |

## Configuração

1. **Secrets** (*Settings → Secrets and variables → Actions*):
   - `BRAPI_TOKEN`: token da brapi.dev (dashboard em brapi.dev/dashboard)
   - `ANTHROPIC_API_KEY`: chave da API da Anthropic (opcional; sem ela o relatório é feito por regras simples)
2. **Permissões** (*Settings → Actions → General → Workflow permissions*): marque *Read and write permissions*.
3. **Publicação** (*Settings → Pages*): *Deploy from a branch*, escolha a branch do projeto e a pasta `/ (root)`.
4. Rode a primeira atualização em *Actions → Atualizar dados → Run workflow*.

## Fontes de dados

| Dado | Fonte | Observação |
|---|---|---|
| Dólar | Banco Central (PTAX) | Cotação de fechamento diário, sem chave |
| Ações, logotipos e dividendos | brapi.dev | Dividendos podem depender do plano da brapi |
| Criptomoedas | brapi.dev ou CoinGecko | Se a brapi não liberar no plano, usa o CoinGecko |
| Relatório | API da Anthropic (Claude) | Opcional |

Se uma fonte falhar, o painel mantém os últimos dados salvos.

## Aviso

Conteúdo **educativo**. Não é recomendação de investimento. Criptomoedas são muito voláteis, e o JCP costuma ter imposto retido na fonte. Os dados podem ter atraso e o passado não garante resultados futuros.

## Prompts da IA

Veja [PROMPT.md](PROMPT.md).
