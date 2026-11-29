# painel-b3

Painel didático da bolsa brasileira (B3) e do dólar, com atualização automática e relatório escrito por IA.

## O que tem

- Maiores altas e baixas entre 10 empresas
- Gráfico do dólar na semana, com valores ao passar o mouse
- Gráficos em linha das 5 melhores e das 5 piores ações do ano
- Relatório curto escrito por IA (Claude)
- Modo claro e modo escuro

## Como funciona

1. O GitHub Actions (`.github/workflows/atualizar.yml`) roda a cada 30 minutos em dias úteis.
2. O script `scripts/atualizar.py` busca o dólar no Banco Central, as ações na brapi.dev e pede o relatório à IA.
3. O resultado é salvo em `dados.json`, que o `index.html` lê.

Se o `dados.json` não existir, o site mostra valores simulados e avisa no topo.

## Configuração

Em *Settings → Secrets and variables → Actions*, crie:

- `BRAPI_TOKEN`: token gratuito da brapi.dev
- `ANTHROPIC_API_KEY`: chave da API da Anthropic (opcional; sem ela o relatório é feito por regras simples)

## Aviso

Conteúdo educativo. Não é recomendação de investimento.

## Prompts da IA

Veja [PROMPT.md](PROMPT.md).
