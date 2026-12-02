#!/usr/bin/env python3
"""
3 estruturas com opções de BOVA11 para o CEO. Black-Scholes + skew.

SEM cotação de mercado: troque PARAMS pelos números reais da mesa (vol implícita
por strike, CDI, taxas de corretagem/emolumentos). Tudo em % do notional.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

# ------------------------------------------------------------------ premissas
R_ANUAL = 0.13           # CDI/Selic (ilustrativo)
VOL_REAL = 0.20          # vol realizada anual do BOVA11
PREMIO_VOL = 0.15        # vol implícita = realizada x (1+prêmio): o "custo de comprar opção"
SKEW_PUT = 0.008         # + pontos de vol por 1% OTM (put)
SKEW_CALL = -0.001       # - pontos de vol por 1% OTM (call)
DRIFT_MES = 0.008        # retorno médio mensal esperado do BOVA11 (~10% a.a.)
T_DF = 4.0
EXEC_CUSTO = 0.05        # 5% do prêmio das opções em custo de execução/spread


def _cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(tipo: str, s: float, k: float, t: float, vol: float, r: float = R_ANUAL) -> float:
    d1 = (math.log(s / k) + (r + vol * vol / 2) * t) / (vol * math.sqrt(t))
    d2 = d1 - vol * math.sqrt(t)
    if tipo == "call":
        return s * _cdf(d1) - k * math.exp(-r * t) * _cdf(d2)
    return k * math.exp(-r * t) * _cdf(-d2) - s * _cdf(-d1)


def iv(tipo: str, k: float, s: float = 100.0) -> float:
    base = VOL_REAL * (1 + PREMIO_VOL)
    otm = (s - k) / s * 100 if tipo == "put" else (k - s) / s * 100
    return max(0.08, base + (SKEW_PUT if tipo == "put" else SKEW_CALL) * max(otm, 0))


def preco(tipo, k, t):
    return bs(tipo, 100.0, k, t, iv(tipo, k)) / 100.0   # fração do notional


def retornos_mensais(rng, n_paths: int, meses: int = 12):
    e = rng.standard_t(T_DF, size=(n_paths, meses)) / math.sqrt(T_DF / (T_DF - 2))
    return DRIFT_MES + VOL_REAL / math.sqrt(12) * e


# =============================================================== EXEMPLO 1: POOL
def exemplo1_pool(n_membros=5000, aporte=20.0, carga=0.25, meses_venc=3,
                  k_long=95, k_short=85, paths=20000):
    """Aportes mensais acumulam e, a cada vencimento, o pool compra put spread de BOVA11.
    O pagamento é repassado aos membros (pass-through): sem promessa, sem risco de subscrição."""
    t = meses_venc / 12
    custo_unit = (preco("put", k_long, t) - preco("put", k_short, t)) * (1 + EXEC_CUSTO)
    orc = aporte * (1 - carga) * meses_venc          # R$ por membro por vencimento
    notional_membro = orc / custo_unit
    teto = (k_long - k_short) / 100
    rng = np.random.default_rng(1)
    r = retornos_mensais(rng, paths)
    per = np.prod(1 + r.reshape(paths, 12 // meses_venc, meses_venc), axis=2) - 1
    pay = np.clip(-per - (100 - k_long) / 100, 0, teto) * notional_membro
    ano = pay.sum(axis=1)
    return {
        "custo_unit_pct": custo_unit * 100, "orc": orc, "notional_membro": notional_membro,
        "payoff_max_membro": teto * notional_membro, "meses_venc": meses_venc,
        "pago_medio_ano": ano.mean(), "aporte_ano": aporte * 12,
        "pass_through": ano.mean() / (aporte * 12),
        "p_zero_ano": (ano == 0).mean(), "p_recebe_mais": (ano > aporte * 12).mean(),
        "receita_casa_mes": n_membros * aporte * carga,
        "aporte_mes_total": n_membros * aporte,
        "cenarios": {x: min(max(-x - (100 - k_long) / 100, 0), teto) * notional_membro
                     for x in (0.05, 0.0, -0.05, -0.10, -0.15, -0.20)},
    }


# ================================================================ EXEMPLO 2: COE
def exemplo2_coe(fee=0.02, prazo=1.0):
    zc = math.exp(-R_ANUAL * prazo)
    orc = 1 - zc - fee
    call = preco("call", 100, prazo)
    part = orc / call
    cen = {x: 1 + part * max(x, 0) for x in (-0.30, -0.10, 0.0, 0.10, 0.20, 0.30, 0.50)}
    cdi = math.exp(R_ANUAL * prazo)
    be = (cdi - 1) / part
    return {"zc": zc, "orc": orc, "call": call, "part": part, "cen": cen, "cdi": cdi, "be": be}


# ============================================================= EXEMPLO 3: COLAR
def exemplo3_colar(k_put=95, k_call=105, paths=20000, fee_aa=0.012):
    custo = (preco("put", k_put, 1 / 12) - preco("call", k_call, 1 / 12)) * (1 + EXEC_CUSTO)
    rng = np.random.default_rng(2)
    r = retornos_mensais(rng, paths)
    colar = np.clip(r, -(100 - k_put) / 100, (k_call - 100) / 100) - custo
    # CDI não incluído: fundo 100% em BOVA11 + colar
    ano_colar = np.prod(1 + colar, axis=1) - 1
    ano_bova = np.prod(1 + r, axis=1) - 1
    dd_c = np.minimum.accumulate(np.cumprod(1 + colar, axis=1), axis=1).min(axis=1) - 1
    dd_b = np.minimum.accumulate(np.cumprod(1 + r, axis=1), axis=1).min(axis=1) - 1
    return {
        "custo_mes": custo, "colar_med": ano_colar.mean(), "bova_med": ano_bova.mean(),
        "colar_p5": np.percentile(ano_colar, 5), "bova_p5": np.percentile(ano_bova, 5),
        "colar_dd": np.percentile(dd_c, 5), "bova_dd": np.percentile(dd_b, 5),
        "colar_pior_mes": colar.min(), "bova_pior_mes": np.percentile(r.min(axis=1), 5),
        "fee_aa": fee_aa,
    }


def main():
    print(f"Premissas: CDI {R_ANUAL:.0%} | vol real {VOL_REAL:.0%} | vol implícita +{PREMIO_VOL:.0%} "
          f"| skew put {SKEW_PUT*100:.1f} pt/1% OTM | execução {EXEC_CUSTO:.0%}")

    print("\n=== EXEMPLO 1: POOL de proteção (R$20/mês -> put spread 95/85 trimestral de BOVA11) ===")
    e1 = exemplo1_pool()
    print(f"  custo do put spread: {e1['custo_unit_pct']:.2f}% do notional | orçamento R${e1['orc']:.0f}/membro/trimestre "
          f"=> notional R${e1['notional_membro']:,.0f} | payoff máximo R${e1['payoff_max_membro']:.0f}")
    print(f"  aporte/ano R${e1['aporte_ano']:.0f} | pago médio/ano R${e1['pago_medio_ano']:.0f} "
          f"({e1['pass_through']:.0%} do aporte) | prob. 12m sem receber nada {e1['p_zero_ano']:.0%} "
          f"| prob. receber mais que aportou {e1['p_recebe_mais']:.0%}")
    print("  Payoff do trimestre conforme retorno do BOVA11 no trimestre:")
    for x, v in e1["cenarios"].items():
        print(f"    BOVA11 {x*100:+5.0f}%  => R${v:7.0f} por membro")
    print(f"  Casa (carga 25%): R${e1['receita_casa_mes']:,.0f}/mês com 5.000 membros "
          f"(sobre R${e1['aporte_mes_total']:,.0f} aportados/mês)")
    print("  Sensibilidade do pass-through à estrutura (vale só até 3M; vol implícita plana é simplificação):")
    for m, kl, ks in ((1, 95, 87), (1, 97, 90), (3, 92, 82), (3, 95, 85), (3, 97, 88)):
        x = exemplo1_pool(meses_venc=m, k_long=kl, k_short=ks)
        print(f"    {m}M {kl}/{ks}: custo {x['custo_unit_pct']:.2f}% | pass-through {x['pass_through']:.0%} "
              f"| P(12m sem receber) {x['p_zero_ano']:.0%}")

    print("\n=== EXEMPLO 2: COE 12m, capital protegido, participação no BOVA11 ===")
    e2 = exemplo2_coe()
    print(f"  zero-cupom {e2['zc']:.1%} + fee 2,0% => orçamento p/ call {e2['orc']:.1%} | "
          f"call ATM 12m {e2['call']:.1%} => participação {e2['part']:.0%}")
    print(f"  CDI no período: {e2['cdi']-1:.1%} | BOVA11 precisa subir {e2['be']:.1%} p/ empatar com CDI")
    for x, v in e2["cen"].items():
        print(f"    BOVA11 {x*100:+4.0f}% => COE resgata {v*100:6.1f}% do capital ({(v-1)*100:+5.1f}% | "
              f"vs CDI {(v-e2['cdi'])*100:+5.1f} pp)")

    print("\n=== EXEMPLO 3: Fundo BOVA11 + colar mensal 95/105 ===")
    e3 = exemplo3_colar()
    print(f"  custo líquido do colar/mês: {e3['custo_mes']*100:+.2f}% do notional")
    print(f"  retorno médio 12m: colar {e3['colar_med']:.1%} vs BOVA11 {e3['bova_med']:.1%}")
    print(f"  pior 5% dos anos: colar {e3['colar_p5']:.1%} vs BOVA11 {e3['bova_p5']:.1%}")
    print(f"  drawdown máx (p5): colar {e3['colar_dd']:.1%} vs BOVA11 {e3['bova_dd']:.1%} | "
          f"pior mês: colar {e3['colar_pior_mes']:.1%}")
    print("  Receita da casa por AUM (taxa de gestão 1,2% a.a.):")
    for aum, rotulo in ((1.2e6, "5.000 clientes x R$20/mês, 1 ano"),
                        (25e6, "100 assessores x 50 clientes x R$5k"),
                        (100e6, "meta de escala")):
        print(f"    AUM R${aum/1e6:5.1f}mi ({rotulo}) => R${aum*e3['fee_aa']:,.0f}/ano")


if __name__ == "__main__":
    main()
