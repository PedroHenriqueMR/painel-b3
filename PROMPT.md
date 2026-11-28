# Prompt usado para gerar o Painel B3

Este projeto foi criado com ajuda de uma IA (Claude, da Anthropic). Abaixo estão os prompts usados, na ordem.

## Prompt inicial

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

## Ajustes pedidos depois

1. **Gráfico do dólar:** ao passar o mouse sobre a linha, mostrar o valor em outros períodos (dias da semana).
2. **Atualização:** os dados passam a ser atualizados a cada 30 minutos.

## Observações

- Os valores exibidos são **simulados** (demonstração didática). Para dados reais, é preciso integrar uma API de cotações (por exemplo, brapi.dev ou a API do Banco Central).
- O conteúdo do painel é educativo e **não é recomendação de investimento**.
