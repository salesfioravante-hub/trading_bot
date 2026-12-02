# Estruturas de opções de BOVA11 para o Seguro do Trader

> Números de `opcoes.py` (plano de R$20 mil, 1.000 clientes, 200 caminhos, 12 meses).
> **Premissas ilustrativas**: Black-Scholes com skew, CDI 13%, vol realizada 20%, vol implícita +15%, execução 0,04% por perna.
> A mesa deve trocar por cotações reais. Rodar: `python3 opcoes.py --paths 200` e `python3 opcoes.py --sens`.

## Pergunta 1: a butterfly gera renda fixa mensal?

Não. Butterfly comprada (calls 95/100/105) e iron butterfly vendida têm o mesmo resultado: lucro máximo só se o BOVA11 fechar exatamente no centro.

| Resultado mensal (% do notional) | Iron butterfly vendida |
|---|---|
| Prêmio recebido | 3,28% |
| Lucro máximo / perda máxima | 3,1% / −1,9% |
| Probabilidade do lucro máximo | 2% |
| Probabilidade da perda máxima | 37% |
| Média por mês | −0,18% (de −0,10% a +0,39% conforme o prêmio de vol) |

É venda de volatilidade: perde quando o mercado se move, no mês em que os saques do pool sobem. A única renda realmente fixa é o CDI (~1,0% ao mês); um box spread trava algo parecido, sem prêmio extra (validar exercício: BOVA11 é americana, IBOV é europeia).

## Pergunta 2: qual estrutura protege melhor o pool?

| Estrutura | Papel | Normal, 12m (R$ mil) | Ruína em pior pop. e crise | p5 no choque (R$ mil) | Veredito |
|---|---|---|---|---|---|
| Sem opções | referência | 260 | 17% | 131 | |
| **Put spread 100/90** | hedge | 259 | 15% | 152 | **Melhor hedge** |
| Put 95 | hedge | 192 | 50% | 115 | Rejeitar |
| Strangle comprado 95/105 | hedge | 208 | 54% | 113 | Rejeitar |
| Straddle comprado 100 | hedge | 240 | 34% | 129 | Rejeitar |
| Backspread 1x2 puts 97/88 | hedge | 258 | 26% | 113 | Rejeitar |
| Iron condor vendido | renda | 268 | 17,5% | 116 | Só com limite |
| Iron butterfly vendida | renda | 247 | 40,5% | 83 | Rejeitar |
| Put credit spread 95/90 | renda | 262 | 23% | 116 | Rejeitar |
| **Teto agregado de saques (≤ 90% das mensalidades)** | contrato | 349 | 0% | 277 | **Melhor proteção** (corta saques em 8% a 22% dos meses) |
| Resseguro stop-loss | resseguro | 221 | 73% | 146 | Só para picos |

Orçamento de risco: 10% das mensalidades por mês; reserva de 1 mês. Choque sistêmico: 2% ao mês, BOVA11 −15%, saques ×3.

## O que isso significa

1. **O risco do pool é de população e de contrato, não de mercado.** Em pior população e crise o déficit é estrutural; opções quase não mexem (17% → 15% no melhor caso). Preço por score, recusa do perfil ruim e teto agregado resolvem.
2. **Opções servem como seguro de choque sistêmico.** O put spread 100/90 é o único hedge que não piora o pool, com custo médio entre R$0,1 mil e R$1,7 mil por mês conforme o modelo de retorno do BOVA11.
3. **Renda de prêmio não substitui o CDI.** O iron condor, com orçamento de 10% das mensalidades, rende ~R$7,6 mil por ano a mais no modelo; o CDI sobre a reserva de R$107 mil rende ~R$13,9 mil por ano sem risco.
4. **Resseguro stop-loss** ajuda em picos (p5 no choque 146 vs 131), mas não em déficit contínuo.

## Sensibilidade (distribuição mensal simples)

Resultado mensal médio (% do notional), BOVA11 com retorno esperado de 10% ao ano:

| Prêmio de vol / skew | Put spread 100/90 | Iron condor | Iron butterfly vendida | Put credit spread |
|---|---|---|---|---|
| 0% / 0,8 pt | −0,08 | +0,18 | −0,06 | +0,04 |
| 15% / 0,8 pt | −0,29 | +0,44 | +0,10 | +0,14 |
| 30% / 0,8 pt | −0,48 | +0,68 | +0,22 | +0,24 |

Perda máxima: 58% (put spread), 8% (condor), 30% (butterfly), 3% (put credit spread) dos meses. Os resultados de renda dependem de o mercado precificar volatilidade acima da realizada.

## Limitações

- O vínculo entre mercado e sinistros é só pelos dias de estresse compartilhados e por um choque sistêmico assumido. Faltam dados reais (quantos alunos zeraram em quedas fortes?).
- O retorno esperado do BOVA11 abaixo do CDI favorece puts; com retorno acima do CDI, o custo do hedge sobe.
- Sem marcação a mercado intramês, margem exigida pela corretora, dividendos nem exercício antecipado (BOVA11 é americana).
- O resseguro é precificado a 1,5× a perda esperada do cenário normal; cotação real pode ser diferente.

## Quem sustenta o pote (`segmentos.py`)

Resultado por tipo de trader (tercis de volatilidade), R$ por cliente/ano. "Recebe" = saques + cashback.

| Plano | Tipo | Paga | Recebe | Resultado dele | Margem da casa |
|---|---|---|---|---|---|
| R$5.000 | mais disciplinado | 560 | 224 | −336 | +196 |
| R$5.000 | mais arriscado | 560 | 387 | −173 | +32 |
| R$20.000 | mais disciplinado | 1.282 | 528 | −754 | +434 |
| R$20.000 | mais arriscado | 1.282 | 891 | −391 | +70 |

O bom trader sustenta a margem, mas recebe menos da metade do que paga: a "rentabilidade" dele é só o cashback, não vem das opções. Risco: seleção adversa (os bons cancelam). Retenção: preço por score, cashback progressivo, benefícios não financeiros. Se o dinheiro dele deve render via opções, é outro produto (investimento, risco dele).

## Retenção do bom trader (`retencao.py`)

Plano de R$20 mil, trader mais disciplinado, 4º ano simulado (R$ por cliente/ano):

| Alavanca | Resultado dele | Margem da casa |
|---|---|---|
| Cashback fixo de 30% | −757 | +437 |
| Cashback progressivo (30/40/50/55%) | −691 | +371 |
| Desconto de 25% por score + cashback fixo | −488 | +248 |
| Desconto de 40% por score + cashback fixo | −326 | +134 |

O progressivo custa +R$32 por cliente/ano (+22%) e se paga se reduzir o churn do bom trader em 3 a 4 pontos percentuais (plano de R$5 mil: ~1 ponto, custo +R$5). Só 29% dos mais disciplinados têm 2 anos seguidos sem saque, então a escada raramente é usada. O desconto por score mexe mais no resultado, mas exige identificar o bom trader na entrada. Nenhuma alavanca deixa o resultado positivo. O efeito sobre o churn não é modelado.
