# Seguro do Trader — desenho de produto que fecha a conta

> Números vêm de `produtos.py` e `sim.py` com **premissas ilustrativas** (vol, edge, estresse, custo de crédito).
> Servem para comparar desenhos, não para prever receita. Troque pelos dados reais dos alunos.
> Qualquer produto com prêmio + pagamento em dinheiro por evento incerto precisa de parecer jurídico (SUSEP/CVM) antes de vender.

## 1. Conclusão

1. **"Reembolsar perda de trader" não se sustenta.** O mercado não é o risco; o comportamento do cliente é. Seleção adversa, risco moral e dias de estresse correlacionados quebram o pool.
2. **A margem de subscrição é pequena** (R$2–18/cliente/mês nos desenhos viáveis; ver §3). Com 1.000 clientes isso não paga estrutura. O lucro vem de **distribuição** (conversão e retenção de lançamentos), **controle de risco** e **custo de pagamento baixo (em espécie/crédito)**.
3. O desenho que para de pé tem 4 travas: **gatilho objetivo, benefício fixo (não proporcional à perda), limite de frequência e precificação por score de risco**.

## 2. Desenhos testados (1.000 clientes, capital R$10 mil, reserva R$30 mil)

Prêmio fixado na premissa "população média + mercado normal". Margem = R$/cliente/mês após opex (15%) e comissão (10%).

| Produto | Prêmio justo | Margem (médio, normal) | Margem (médio, crise) | Margem (ruim, normal) | Ruína (médio, crise) |
|---|---|---|---|---|---|
| **A** Reembolso proporcional da perda diária (franquia 5%) | R$145 | +29 | −39 | −150 | 100% |
| **B** Benefício fixo R$300 em dinheiro, gatilho 8%, 1 por trimestre | R$33 | +6 | −8 | −21 | 100% |
| **C** Crédito R$600 nominal (custo real 12%), gatilho 5% | R$29 | +6 | −3 | −12 | 63% |
| **C2** Crédito R$600 nominal, gatilho 8%, 1 por trimestre | R$8 | +2 | −2 | −5 | 8% |
| **D** Paramétrico de mercado (queda semanal IBOV 5%→8%, limite R$1.000) | R$193 por R$1.000 de limite | +39 (c/ hedge) | −252 (prêmio fixo) / **+144 (reprecificado)** | n/a (não depende do trader) | n/a |

Leituras:
- **A** é o único que parece "seguro de verdade", e o mais frágil: 7,6 sinistros por cliente/ano na população média. Quem opera mal (população "ruim") dá prejuízo em qualquer cenário.
- **B/C/C2** só ficam de pé se houver **score de risco que recuse ou precifique mais caro o perfil ruim** e **reserva** para a crise. O prêmio é barato porque o benefício é fixo e raro.
- **D** é o único em que opções de BOVA11 são o hedge exato: sem hedge a ruína é 47% (mercado normal) e 95% (crise); com hedge a margem é determinística (~20% do prêmio **se reprecificado todo mês**). O custo: em crise o prêmio sobe para ~R$720 por R$1.000 de limite, justamente quando o cliente mais quer proteção.
- Nenhum desenho elimina a dependência da crise: **reserva de capital e/ou resseguro** continuam obrigatórios.

## 3. Como o escritório lucra (em ordem de importância)

| Fonte | Ordem de grandeza (ilustrativa) | Comentário |
|---|---|---|
| **1. Conversão do lançamento** (Escudo como bônus em crédito, produto C2) | custo do bônus ~R$53/aluno/ano; paga-se com **+3% de conversão** (ticket R$1.997) ou **+6%** (ticket R$997) | Maior alavanca. Custo capitado = nº de vagas × custo. Premissa de resgate (60%) e custo (20%) é chute. |
| **2. Retenção / LTV** de mentoria ou assinatura | benefício condicionado a uso de diário/regras | Reduz churn e melhora o comportamento do aluno (menos sinistros). |
| **3. Dados / score de risco** | ativo estratégico | Permite precificar por perfil, recusar o pior e vender coisas melhores. |
| **4. Comissão de parceiro licenciado** (seguradora/corretora) em B ou D | % do prêmio | Escritório vira distribuidor e hedger; quem assume o risco é o parceiro. |
| **5. Margem de subscrição própria** | R$2–18/cliente/mês | A pior fonte: pequena, volátil e a mais regulada. |

## 4. Gatilhos de pagamento

| Gatilho | Verificação | Dificuldade de fraudar | Hedgeável | Uso |
|---|---|---|---|---|
| Perda diária ≥ X% do capital declarado | extrato B3 / API da corretora, conta única | média (contas paralelas, aportes) | não | B, C |
| **Drawdown acumulado (5–10 dias) ≥ X% desde o pico** | idem | **alta** (exige perda sustentada) | não | **melhor gatilho para dinheiro** |
| Zeragem compulsória / stop-out pela corretora | comunicado/log da corretora | alta | não | objetivo, baixo volume |
| Evento de mercado (IBOV semanal ≤ −5%, circuit breaker) | dado público | **impossível** | **sim** (put spread) | D |
| Falha operacional (queda de plataforma com posição aberta) | log da corretora | média | não | nicho; gera atrito e litígio |

**Condições para pagar** (anti-fraude e risco moral):
1. Conta única vinculada por API/extrato oficial; capital declarado limita o valor.
2. Carência de 30 dias e intervalo mínimo entre sinistros (63 dias nas simulações).
3. Perda medida líquida de aportes; aporte recente invalida o gatilho.
4. Benefício **fixo ou em tranches**, nunca proporcional à perda (proporcional incentiva perder).
5. Stop diário definido pelo trader e registrado antes (regra do contrato).
6. **Protocolo pós-sinistro**: pausa de 2 dias + revisão do diário com mentor. É controle de risco e entrega valor ao cliente.
7. Teto anual por cliente e exclusão de fraude comprovada.

## 5. Como vender a cobertura

**Posicionamento:** "rede de segurança para o dia ruim", **não** "garantia contra perder". Evite qualquer promessa de proteção de capital (regulatório, reputacional e incentiva risco).

1. **Diagnóstico de risco gratuito** (upload de extrato/diário → score → cotação personalizada). Gera lead, dado e filtro de seleção adversa em um só passo.
2. **Storytelling do "dia de fúria".** Todo trader tem um; a campanha é o que fazer depois dele, não o reembolso.
3. **Bônus de lançamento com escassez** (primeiras N vagas, Escudo em crédito incluso). Custo capitado e ligado ao lançamento que você já faz.
4. **Benefício condicionado a comportamento** (diário preenchido, stop registrado): retém aluno e reduz sinistro.
5. **Degraus:** Escudo Essencial (crédito, incluso na mentoria) → Escudo Cash (B, só via parceiro licenciado, ~R$39–49/mês) → Escudo Crash (D, para investidores com carteira, cotado por limite, reprecificado mensalmente).
6. **Objeção principal:** "nunca vou precisar" (excesso de confiança). Responda com o diagnóstico: o score mostra a probabilidade de um dia de fúria no perfil dele.

**Risco de demanda (honesto):** quem mais precisa é quem menos compra. Teste com **lista de espera com depósito reembolsável** antes de qualquer desenvolvimento jurídico/técnico.

## 6. Plano de validação

| Prazo | Entrega | Critério de avanço |
|---|---|---|
| 0–30 dias | Parecer jurídico; pesquisa + lista de espera com depósito (50–100 alunos); coleta (com consentimento) do histórico de perdas diárias | ≥ X% de depósitos; distribuição real de perdas |
| 30–60 dias | Recalibrar `produtos.py` com dados reais; piloto do **C2 como bônus** num lançamento | sinistros/cliente/ano ≤ premissa; uplift de conversão ≥ ponto de equilíbrio |
| 60–90 dias | Conversa com seguradora/corretora (B) e mesa de opções (D) | cotação do parceiro e custo real do hedge |

## 7. Alternativa próxima: mesa proprietária (prop)

O trader paga uma taxa, opera capital da mesa com stop diário/drawdown automático e divide lucro. O risco da mesa é limitado pela regra, não por cálculo atuarial. Receita vem de taxas, mas o setor tem muita picaretagem e exige o mesmo cuidado regulatório e reputacional.
