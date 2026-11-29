# Prompts usados para gerar o Painel B3

Este projeto foi criado em conversa com uma IA (Claude, da Anthropic). Abaixo estão os pedidos, na ordem em que foram feitos.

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

## 2. Evolução do projeto (pedidos seguintes)

**Dados e automação**
1. Gráfico do dólar: ao passar o mouse sobre a linha, mostrar o valor em outros períodos.
2. Atualização a cada 30 minutos.
3. Usar a API do Banco Central (dólar PTAX) e uma API de cotações (brapi.dev) para dados reais.
4. Publicar no GitHub Pages e automatizar a busca de dados com GitHub Actions, salvando em `dados.json`.
5. Relatório "o que acompanhar" escrito por IA (Claude) a cada atualização, sem recomendar compra ou venda.
6. Mudança de período das ações: de "no ano" para **últimos 3 meses**, com histórico diário.

**Novas telas**
7. Tela separada de **dividendos**, com as 5 ações de maior alta em 3 meses e os proventos pagos no período.
8. Tela de **criptomoedas**, com as 5 de maior valorização e gráfico dos últimos 3 meses.
9. Título do painel: **Bolsa, Dólar e Cripto**.

**Experiência**
10. Tela de loading com moeda girando antes de abrir o painel (3 s, depois reduzida para 2 s).
11. Loading ao ir para Dividendos: moeda caindo em uma carteira.
12. Loading ao ir para Cripto: raio.
13. Loading também ao voltar para o Painel.
14. Valores no formato `R$ 123,00` em todas as páginas.
15. Mostrar o ícone (logotipo) das ações e das moedas.
16. Tradução do site para português, inglês e espanhol; depois, remoção do espanhol (ficaram português e inglês).
17. Escolha entre modo claro e escuro.

## 3. Prompt usado dentro da automação

O script `scripts/atualizar.py` envia à IA, a cada atualização:

- **Instrução de sistema:** analista financeiro didático, em português do Brasil, para iniciantes. Nunca recomendar comprar ou vender, não inventar notícias nem dados além dos fornecidos e diferenciar a variação do dia da variação de 3 meses.
- **Pedido:** relatório curto (até 150 palavras) com 5 linhas, cada uma começando com `- `: destaque do dia, melhores ações em 3 meses, piores ações em 3 meses, movimentação do dólar e destaque das criptomoedas (lembrando que são muito voláteis). Texto puro, sem markdown.
- **Dados enviados:** preço, variação do dia e de 3 meses de cada ação, variação do dólar e as 5 criptomoedas que mais subiram, tudo formatado em `R$ 1.234,56` e `+1,27%`.

## Observações

- Conteúdo educativo, **não é recomendação de investimento**.
- As chaves de API ficam nos *Secrets* do GitHub, nunca no código.
- Os dividendos e a cripto da brapi podem exigir plano pago; o script tem alternativas (CoinGecko para cripto) e segue sem dividendos quando o plano não os libera.
