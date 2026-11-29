# Prompts usados para gerar o Painel B3

Este projeto foi criado com ajuda de uma IA (Claude, da Anthropic). Abaixo estão os prompts, na ordem em que foram usados.

## 1. Prompt inicial

> Você é um gestor financeiro.
> Você vai realizar a verificação da bolsa de valores brasileira.
> Mostrando as ações com melhor valorização e desvalorização a cada atualização. (Então realizar a atualização em tempo real a cada atualização.) (Máximo 10 empresas na bolsa)
> Mostra valorização do Dólar semanal com gráfico em tempo real.
> O gráfico em linha mostrando as cinco melhores empresas no ano em relação a sua valorização.
> O gráfico em linha mostrando as cinco piores empresas no ano em relação a sua desvalorização.
> Criar um relatório curto com informações de ações a se acompanhar.
>
> **WEB.**
> Criar um site dinâmico com todas as informações acima.
> O usuário vai poder escolher se prefere o site modo dark ou não.
> Algo bem didático.

## 2. Ajustes pedidos depois

1. **Gráfico do dólar:** ao passar o mouse sobre a linha, mostrar o valor em outros períodos.
2. **Atualização:** os dados são atualizados a cada 30 minutos.
3. **Dados reais:** usar a API do Banco Central (dólar PTAX) e uma API de cotações (brapi.dev) para as ações.
4. **Automação no Git:** o GitHub Actions busca os dados e salva em `dados.json`, que o site lê.
5. **Relatório com IA:** o relatório "o que acompanhar" passa a ser escrito por uma IA (Claude) a cada atualização, sem recomendar compra ou venda.

## 3. Prompt usado dentro da automação (relatório por IA)

O script `scripts/atualizar.py` envia à IA, a cada atualização:

- **Instrução de sistema:** analista financeiro didático, em português do Brasil, para iniciantes. Nunca recomendar comprar ou vender e não inventar notícias nem dados.
- **Pedido:** relatório curto (até 130 palavras) com 4 linhas: destaque do dia, o que acompanhar nas melhores do ano, o que acompanhar nas piores do ano e uma nota sobre o dólar.
- **Dados enviados:** preço, variação do dia e variação do ano de cada ação, mais a variação semanal do dólar.

## Observações

- Conteúdo educativo, **não é recomendação de investimento**.
- Chaves de API ficam nos *Secrets* do GitHub, nunca no código.
