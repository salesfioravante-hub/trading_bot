# Proteção com opções de BOVA11 — 3 modelos para o CEO

> Números: `estruturas.py` (Black-Scholes com skew, CDI 13%, vol real 20%, vol implícita +15%, execução 5%).
> **Não são cotações de mercado.** A mesa deve trocar as premissas por preços reais antes de qualquer decisão.
> Veículo, nome do produto e comunicação dependem de parecer jurídico/compliance. Não usar a palavra "seguro" sem seguradora autorizada.

## Princípio comum (a mensagem para o CEO)

- Dinheiro de cliente aplicado em opções por um especialista é **investimento** (fundo, carteira ou produto estruturado), não seguro. O cliente fica com o payoff das opções; a casa **não promete** pagamento.
- A casa ganha com **taxas e spread**, não com "acertar" em opções. Comprar opção custa mais do que ela paga em média (prêmio de vol, skew, execução). Se o especialista vender volatilidade para "melhorar o retorno", o fundo assume risco de cauda e vira outro produto, com outra divulgação.
- **Ticket de R$20 não sustenta rede de assessores.** Receita por cliente (ver §Assessores) é de ~R$24–60/ano. O R$20 funciona como entrada digital; a venda assistida precisa de ticket maior.

---

## Exemplo 1 — Pool de proteção (R$20/mês vira put spread de BOVA11, payoff repassado)

**Como funciona:** os aportes mensais de todos os membros acumulam; a cada trimestre o pool compra put spread 95/85 de BOVA11 (75% do aporte vira opção, 25% é carga). O payoff é repassado aos membros proporcionalmente. Não há promessa de valor: o benefício é o que as opções pagarem. Por construção não há risco de subscrição para a casa.

| Item | Valor (ilustrativo) |
|---|---|
| Custo do put spread | 1,11% do notional |
| R$45/membro/trimestre compra notional de | R$4.072; payoff máximo R$407 |
| BOVA11 −5% / −10% / −15% no trimestre | R$0 / R$204 / R$407 por membro |
| Aporte anual vs pago médio | R$240 vs R$162 (**67%**) |
| Probabilidade de 12 meses sem receber nada | 40% |
| Probabilidade de receber mais do que aportou | 30% |
| Receita da casa (carga 25%) com 5.000 membros | R$25 mil/mês |

**Dinâmica de lucro:** carga de 25% sobre o aporte (distribuição + gestão + custo operacional). A escolha de strikes e vencimentos é o que o especialista agrega: o pass-through varia de 38% a 82% conforme a estrutura (1M 95/87 = 38%; 3M 97/88 = 82%).

**Veículo provável:** fundo de investimento registrado, com gestora licenciada, cotas e regulamento; distribuição pela rede de assessores via corretora. Não é seguro.

**Riscos:** o membro recebe de volta menos do que aporta (como em qualquer seguro), e 40% terão um ano sem receber nada; comunicação precisa ser clara. Liquidez e série das opções precisam ser verificadas.

## Exemplo 2 — COE de capital protegido (BOVA11), distribuído pelos assessores

**Como funciona:** banco emissor estrutura um COE de 12 meses: zero-cupom (87,8%) + 2,0% de fee + call de BOVA11 com o restante (10,2%) = participação de **64%** na alta. Capital protegido no vencimento (risco de crédito do emissor; COE não tem FGC).

| BOVA11 em 12 meses | COE resgata | vs CDI do período (13,9%) |
|---|---|---|
| −30% a 0% | 100,0% | −13,9 p.p. |
| +10% | 106,4% | −7,5 p.p. |
| +20% | 112,7% | −1,2 p.p. |
| +30% | 119,1% | +5,2 p.p. |
| +50% | 131,8% | +17,9 p.p. |

**Dinâmica de lucro:** fee de estruturação/distribuição (2% no exemplo) dividido entre emissor, escritório e assessor. A mesa de opções do escritório pode atuar como estruturadora/consultora do emissor.

**Honestidade comercial:** com CDI alto, "proteger capital" custa ~14% de renda fixa em 12 meses; o BOVA11 precisa subir ~22% para empatar com o CDI. Vende melhor para quem já quer exposição a ações e tem medo de perder, não para quem aceita CDI.

**Prós:** canal conhecido, assessor já vende COE, risco regulatório baixo para a casa (o banco emite). **Contras:** mínimos de aplicação costumam ser bem maiores que R$20 (validar com o emissor).

## Exemplo 3 — Fundo "Escudo BOVA": BOVA11 + colar mensal (put 95%, call 105%)

**Como funciona:** o fundo compra BOVA11 e faz colar mensal (compra put 95%, vende call 105%). Com juros altos o colar sai com crédito (−0,24% de custo líquido/mês no modelo). Aportes recorrentes (PIX/débito) a partir de R$20.

| 12 meses, 20 mil simulações | Colar | BOVA11 |
|---|---|---|
| Retorno médio | 10,1% | 10,0% |
| Pior 5% dos anos | −10,3% | −22,2% |
| Drawdown máximo (p5) | −13,7% | −25,8% |
| Pior mês | −4,8% (piso do colar) | −18,7% (pior mês do ano, p5) |

**Dinâmica de lucro:** taxa de gestão de 1,2% a.a. sobre o patrimônio (exemplo), com parte repassada ao assessor.

| Patrimônio | Receita anual da casa |
|---|---|
| R$1,2 mi (5.000 clientes × R$20/mês × 1 ano) | R$14 mil |
| R$25 mi (100 assessores × 50 clientes × R$5 mil) | R$300 mil |
| R$100 mi | R$1,2 mi |

**Leitura:** só vira negócio com **ticket médio de milhares de reais por cliente**, não com R$20. O colar reduz o drawdown pela metade, mas limita a alta a ~5% ao mês (o modelo usa premissas favoráveis de retorno e skew).

---

## Comparativo

| | 1) Pool de proteção | 2) COE protegido | 3) Fundo com colar |
|---|---|---|---|
| Quem assume o risco | membro (payoff variável) | emissor (crédito) | cotista |
| Veículo | fundo / gestora | banco emissor | fundo / gestora |
| Receita da casa | carga 25% | fee 2% upfront | 1,2% a.a. do PL |
| Ticket viável | R$20+ (digital) | R$ mil (validar) | R$20+ recorrente, escala em R$ mil |
| Prazo para lançar | longo (regulamentação) | curto (60–90 dias) | médio |
| Risco regulatório | médio/alto | baixo | médio |
| Dependência do especialista | alta (estrutura) | média | média |

## Assessores: como fazer vender

**Economia do assessor** (exemplo): com carga de 25% e 10 p.p. para o assessor, R$20/mês rende R$2/mês por cliente: 100 clientes = R$2,4 mil/ano. Não paga o tempo de venda.
- **Venda assistida:** ticket mínimo R$100–200/mês (pool) ou R$5 mil+ (fundo/COE).
- **R$20:** apenas autoatendimento digital (audiência do professor, lançamentos), sem comissão de assessor.

**Rampa:**
1. **Prateleira:** aprovar produto na corretora (compliance, suitability, material regulatório).
2. **Treinamento:** 1 hora para o assessor explicar payoff com a tabela de cenários (acima), sem promessa de retorno.
3. **Cross-sell** na carteira atual: "proteger o que você já tem" (clientes com BOVA11/ações em carteira).
4. **Campanha de dias ruins:** usar quedas do mercado como gancho para o assessor falar com clientes.
5. **Painel de assessor:** quantas propostas, ticket médio, retenção.

## Ordem sugerida

| Fase | O quê | Por quê |
|---|---|---|
| 1 (0–90 dias) | COE (Exemplo 2) com banco parceiro | rápido, canal pronto, risco regulatório baixo |
| 2 (3–6 meses) | Fundo com colar (Exemplo 3) | recorrente, escala com PL |
| 3 (6–12 meses) | Pool de proteção (Exemplo 1) | produto mais próximo da ideia original, mas o mais exigente em regulamentação |

## Pendências para decidir

- Parecer jurídico/compliance sobre veículo e linguagem.
- Cotações reais de BOVA11 (strikes, vencimentos, vol implícita, liquidez) e taxas de execução.
- Credenciais: gestão de recursos (CVM/ANBIMA) para o especialista; assessores só distribuem.
- Dados reais da base de clientes: ticket médio, perfil de risco, posição em BOVA11.
