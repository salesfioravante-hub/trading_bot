# Seguro do Trader por tamanho de conta (R$1.000 / R$5.000 / R$20.000)

> Números de `tiers.py` (1.000 clientes por plano, 12 meses, 60 caminhos de Monte Carlo).
> **Premissas ilustrativas**: vol diária, edge, compliance do stop, custo do crédito. Recalibrar com dados reais dos alunos.

## Pré-condição regulatória (uma vez)

Chamar de "seguro" um produto em que o cliente paga prêmio e recebe dinheiro por evento incerto exige **seguradora autorizada pela SUSEP** como emissora (o escritório entra como corretor/distribuidor e desenha/hedgeia o risco), ou outra estrutura validada por advogado. Sem isso, o marketing de "seguro" é o maior risco do projeto. Toda peça de venda deve mostrar a tabela de saque e dizer que o benefício **não reembolsa a perda**.

## Mecânica comum aos 3 planos

- **Gatilho:** drawdown pico→vale dentro do mês, em % do capital declarado e comprovado.
- **Saque por faixa:** valor **fixo** da maior faixa atingida (não proporcional à perda: evita incentivo a perder).
- **Regra de risco:** stop diário obrigatório. O saque só vale se houve no máximo 1 dia no mês com perda acima de 1,2× o stop (verificável no extrato).
- **Intervalo entre saques** (2–3 meses) e **cashback** para quem fica 12 meses sem saque.
- **Conta única vinculada** (API da corretora ou extrato oficial), carência de 30 dias, capital comprovado limita o benefício.

## Os três planos

| | PEQUENO R$1.000 | MÉDIO R$5.000 | GRANDE R$20.000 |
|---|---|---|---|
| Stop diário obrigatório | 4% (R$40) | 2,5% (R$125) | 1,5% (R$300) |
| **Prêmio calibrado** | **R$21,9/mês** (26,3% do capital/ano) | **R$46,7/mês** (11,2%/ano) | **R$106,8/mês** (6,4%/ano) |
| Faixa 1 | DD ≥ 20% (R$200) → **R$50** | DD ≥ 15% (R$750) → **R$150** | DD ≥ 10% (R$2.000) → **R$500** |
| Faixa 2 | DD ≥ 30% (R$300) → **R$120** | DD ≥ 20% (R$1.000) → **R$350** | DD ≥ 15% (R$3.000) → **R$1.500** |
| Faixa 3 | DD ≥ 40% (R$400) → **R$200** | DD ≥ 25% (R$1.250) → **R$750** | DD ≥ 20% (R$4.000) → **R$3.000** |
| Frequência (clientes-mês) F1/F2/F3 | 12,5% / 3,1% / 0,9% | 6,7% / 2,0% / 0,8% | 6,0% / 0,8% / 0,2% |
| Intervalo entre saques | 2 meses | 3 meses | 3 meses |
| Cashback (12 meses sem saque) | 25% (só 5% dos clientes chegam lá) | 25% (22% chegam) | 30% (37% chegam) |
| Pedidos negados por violação | 15% | 18% | 25% |
| Receita de prêmios (1.000 clientes) | R$263 mil/ano | R$560 mil/ano | R$1,28 mi/ano |
| **Margem base** (R$/cliente/mês) | +4,4 | +9,4 | +21,4 |
| Margem em crise | +3,3 | +5,6 | +10,6 |
| Margem população pior + crise | +0,9 | **−1,4** | **−6,0 (ruína 20%)** |
| Reserva p95 no pior cenário (1.000 clientes) | R$11 mil | R$40 mil | **R$139 mil** |
| Margem anual (1.000 clientes, base) | ~R$53 mil | ~R$112 mil | ~R$256 mil |

### Leitura por plano

- **PEQUENO:** quase evento certo (12,5% dos meses pagam algo). O prêmio de ~R$22 (parecido com o R$20 que você citou) equivale a **26% do capital por ano**. Fraco como produto de margem; funciona como **porta de entrada** para mentoria e upgrade.
- **MÉDIO:** melhor encaixe preço × valor (11%/ano do capital). Margem moderada, frágil em crise.
- **GRANDE:** prêmio baixo em % do capital e maior margem em R$, mas **risco de cauda concentrado** (saques de R$3.000): exige reserva maior ou resseguro/stop-loss.

## Dinâmicas de "sacar o seguro" (menu e efeito medido)

| Dinâmica | Como funciona | Efeito (simulação) |
|---|---|---|
| **1. Saque por faixa (padrão)** | Pix com valor fixo da faixa atingida | Base dos 3 planos |
| **2. Saque 100% Pix imediato** | Aprovação automática, 1 dia útil | Ideal no PEQUENO (valor baixo, zero atrito) |
| **3. Pix + crédito de mentoria (50/50)** | Metade em dinheiro, metade em crédito (custo real ~12%) | PEQUENO: prêmio cai de **R$21,9 para R$12,2** (14,6%/ano). Validar custo e juridicamente. |
| **4. Saque em 2 parcelas (70% / 30% após 5 pregões)** | A 2ª parcela só sai se não houver nova violação do stop | Reduz risco moral; MÉDIO e GRANDE |
| **5. Cashback de fidelidade** | Devolve 25–30% dos prêmios no 12º mês sem saque | Prêmio ~11–25% maior, mas **amortece o choque**: margem no pior cenário do MÉDIO é −1,4 com cashback vs −3,7 sem; do GRANDE, −6,0 vs −15,2 |
| **6. Escada de cobertura** | Carência 30 dias; cobertura 50% até o mês 3 | Reduz seleção adversa (não quantificado) |
| **7. Tolerância a violação do stop** | 0 dias (rígido) vs 1 dia | MÉDIO: prêmio cai de R$46,7 para **R$24,4**, mas **62% dos pedidos seriam negados**. Inviável reputacionalmente |

### Fluxo do saque (passo a passo)

1. **Fechamento do mês (último pregão):** o sistema lê extrato/API (validar disponibilidade e latência; Área do Investidor B3 como fonte alternativa) e calcula drawdown e violações.
2. **D+1:** notificação "Você atingiu a Faixa X: saque de R$Y" ou "pedido negado: violação do stop em DD/MM" (com o extrato anexado).
3. **D+2:** cliente confirma a chave Pix (titular) e aceita o **protocolo pós-saque** (pausa de 2 pregões e revisão do diário).
4. **D+3 a D+5:** Pix. PEQUENO: 100%. MÉDIO/GRANDE: 70% agora e 30% após 5 pregões sem nova violação. GRANDE faixa 3: revisão humana antes de pagar.
5. **Contestação:** canal de 5 dias úteis para revisar negativas.
6. **Cashback:** no 12º mês sem saque pago.

## Pontos críticos

1. **Negativas:** com stop obrigatório, 15–25% dos pedidos elegíveis são negados. Meta de negativa abaixo de 10% (mais comunicação, alertas de stop no dia) é questão de reputação.
2. **Incentivo perverso:** a margem **sobe** se o cliente descumpre o stop (cenário "compliance 70%": +6,3 / +12,3 / +27,9). Não otimizar a margem pela negativa; monitorar como KPI de risco reputacional.
3. **Cauda do GRANDE:** 20% de ruína no pior cenário. Reserva ≥ 1,3× o prêmio mensal ou resseguro.
4. **Verificação:** tudo depende de extrato confiável e conta única. Contas paralelas anulam o desenho.
5. **Margem pequena:** R$4–21/cliente/mês antes de custos fixos (jurídico, tecnologia, atendimento, parceiro licenciado). O lucro relevante vem de distribuição e retenção (ver `PRODUTO.md`).

## Como vender

| | Ângulo | Canal |
|---|---|---|
| **PEQUENO** | "Seu dia de fúria não zera a conta. Se o mês bater a Faixa 1, você saca R$50 em 1 dia útil." Entrada para a mentoria. | Digital (sua audiência), sem comissão de assessor |
| **MÉDIO** | "Respeite o stop e a gente cobre a sangria: até R$750 na Faixa 3." | Audiência + assessores (comissão 10% ≈ R$56/cliente/ano) |
| **GRANDE** | "Proteção de drawdown para capital sério: até R$3.000 quando a conta cai 20% no mês." | Assessores (≈ R$128/cliente/ano de comissão) e relacionamento direto |

Regras de comunicação: sempre mostrar a tabela de saque, dizer que não reembolsa a perda e que exige stop; nunca "garantia" nem "capital protegido".

## Próximos passos

1. Parecer jurídico/SUSEP e conversa com seguradora parceira.
2. Dados reais: distribuição de drawdown mensal e alavancagem dos alunos por tamanho de conta.
3. Teste de demanda com lista de espera paga (reembolsável) nos 3 planos.
4. Recalibrar `tiers.py` e cotar resseguro para o GRANDE.
