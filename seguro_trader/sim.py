#!/usr/bin/env python3
"""
Monte Carlo do "Seguro do Trader" (pool de apólices + hedge de cauda).

TODOS os parâmetros de comportamento do trader são PREMISSAS, não dados.
Troque pelos números reais dos seus alunos antes de tirar conclusões.

Modelo (por dia, por cliente):
  pnl_% = mu + sigma_i * m_dia * t_student(df)          (% do capital)
  - m_dia = 1 em dia normal, STRESS_MULT em dia de estresse (comum a todos
    => sinistros correlacionados)
  - sigma_i ~ lognormal (traders heterogêneos)
  - seleção adversa: compradores têm mu pior e sigma maior que a população
  - risco moral: segurado opera maior (sigma * (1 + moral_hazard))
Sinistro do dia:
  perda = max(0, -pnl_% - franquia) * capital
  pagamento = min(cobertura * perda, teto_por_sinistro)
  teto mensal por cliente aplicado proporcionalmente.
Pool:
  + prêmio mensal  - sinistros  - opex  - custo do hedge  + payoff do hedge
  Hedge (strangle/straddle em opções semanais de BOVA11) = proxy: custo fixo
  mensal, payoff concentrado nos dias de estresse, com eficiência < 1 (theta).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace

import numpy as np

DIAS_MES = 21
MESES = 12


@dataclass(frozen=True)
class Params:
    # --- carteira ---
    n_clientes: int = 1000
    capital: float = 10_000.0
    premio_mensal: float = 100.0
    reserva_inicial: float = 30_000.0
    # --- produto ---
    franquia: float = 0.05          # perda diária (% capital) abaixo da qual não paga
    cobertura: float = 0.50         # % da perda acima da franquia que é reembolsada
    teto_sinistro: float = 500.0    # R$ por sinistro
    teto_mensal: float = 1_000.0    # R$ por cliente/mês
    # --- trader (PREMISSAS) ---
    mu_dia: float = -0.001          # edge diário médio (% capital): levemente negativo
    sigma_dia: float = 0.015        # vol diária mediana do P&L (% capital)
    sigma_disp: float = 0.40        # dispersão lognormal entre traders
    t_df: float = 4.0               # caudas gordas
    # --- mercado ---
    p_estresse: float = 0.08        # fração de dias de estresse (gap, FOMC, stop-run)
    mult_estresse: float = 2.0      # vol multiplicada no estresse
    # --- seleção adversa / risco moral ---
    sel_adversa_mu: float = -0.0005 # mu adicional (pior) de quem compra
    sel_adversa_sigma: float = 0.20 # sigma +20% em quem compra
    risco_moral: float = 0.15       # segurado opera 15% maior
    # --- custos ---
    opex_pct: float = 0.15          # % do prêmio (verificação, antifraude, suporte, IOF etc.)
    comissao_pct: float = 0.10      # % do prêmio (distribuição/parceiro)
    hedge_pct: float = 0.10         # % do prêmio gasto em opções (0 = sem hedge)
    hedge_eficiencia: float = 0.80  # payoff esperado / custo (theta come o resto)


def simular(p: Params, n_paths: int = 500, seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    n, T = p.n_clientes, DIAS_MES * MESES

    premio_total_mes = p.n_clientes * p.premio_mensal
    custo_hedge_mes = premio_total_mes * p.hedge_pct
    custo_hedge_dia = custo_hedge_mes / DIAS_MES
    # payoff do hedge concentrado nos dias de estresse (soma esperada = custo*eficiência)
    payoff_hedge_dia_estresse = (
        custo_hedge_dia * p.hedge_eficiencia / p.p_estresse if p.p_estresse > 0 else 0.0
    )
    custo_fixo_mes = premio_total_mes * (p.opex_pct + p.comissao_pct)

    saldo_final = np.empty(n_paths)
    ruina = np.zeros(n_paths, dtype=bool)
    sinistralidade = np.empty(n_paths)
    pior_dia = np.empty(n_paths)
    pior_dia_vs_premio = np.empty(n_paths)
    freq_sinistro = np.empty(n_paths)

    sigma_base = p.sigma_dia * (1 + p.sel_adversa_sigma) * (1 + p.risco_moral)
    mu_base = p.mu_dia + p.sel_adversa_mu

    for k in range(n_paths):
        sigma_i = sigma_base * rng.lognormal(0.0, p.sigma_disp, size=(n, 1))
        estresse = rng.random(T) < p.p_estresse
        m = np.where(estresse, p.mult_estresse, 1.0)[None, :]
        eps = rng.standard_t(p.t_df, size=(n, T)) / np.sqrt(p.t_df / (p.t_df - 2))
        pnl = mu_base + sigma_i * m * eps                      # % do capital

        perda = np.maximum(0.0, -pnl - p.franquia) * p.capital  # R$ acima da franquia
        pago = np.minimum(p.cobertura * perda, p.teto_sinistro)  # (n, T)

        # teto mensal por cliente (proporcional dentro do mês)
        pm = pago.reshape(n, MESES, DIAS_MES)
        soma = pm.sum(axis=2, keepdims=True)
        fator = np.where(soma > p.teto_mensal, p.teto_mensal / np.maximum(soma, 1e-9), 1.0)
        pago = (pm * fator).reshape(n, T)

        sinistro_dia = pago.sum(axis=0)                          # (T,)

        fluxo = -sinistro_dia - custo_hedge_dia + np.where(estresse, payoff_hedge_dia_estresse, 0.0)
        fluxo = fluxo.copy()
        for mes in range(MESES):
            i = mes * DIAS_MES
            fluxo[i] += premio_total_mes - custo_fixo_mes

        saldo = p.reserva_inicial + np.cumsum(fluxo)
        saldo_final[k] = saldo[-1]
        ruina[k] = saldo.min() < 0
        sinistralidade[k] = sinistro_dia.sum() / (premio_total_mes * MESES)
        pior_dia[k] = sinistro_dia.max()
        pior_dia_vs_premio[k] = sinistro_dia.max() / premio_total_mes
        freq_sinistro[k] = (pago > 0).sum() / pago.size

    return {
        "sinistralidade_media": sinistralidade.mean(),
        "sinistralidade_p95": np.percentile(sinistralidade, 95),
        "saldo_final_medio": saldo_final.mean(),
        "saldo_final_p5": np.percentile(saldo_final, 5),
        "prob_ruina": ruina.mean(),
        "pior_dia_p95": np.percentile(pior_dia, 95),
        "pior_dia_x_premio_mensal_p95": np.percentile(pior_dia_vs_premio, 95),
        "freq_sinistro_cliente_dia": freq_sinistro.mean(),
    }


def fmt(nome: str, r: dict) -> str:
    return (
        f"{nome:<44} "
        f"sin.={r['sinistralidade_media']*100:6.0f}%  "
        f"saldo12m={r['saldo_final_medio']/1e3:8.0f}k  "
        f"p5={r['saldo_final_p5']/1e3:8.0f}k  "
        f"ruína={r['prob_ruina']*100:5.1f}%  "
        f"pior dia(p95)={r['pior_dia_x_premio_mensal_p95']*100:4.0f}% do prêmio/mês"
    )


def premio_equilibrio(p: Params, alvo_sin: float = 0.60, n_paths: int = 200) -> float:
    """Prêmio mensal p/ sinistralidade média = alvo (sinistros não dependem do prêmio)."""
    r = simular(p, n_paths=n_paths)
    return p.premio_mensal * r["sinistralidade_media"] / alvo_sin


def main() -> None:
    ap = argparse.ArgumentParser(description="Monte Carlo do Seguro do Trader")
    ap.add_argument("--paths", type=int, default=400)
    ap.add_argument("--clientes", type=int, default=1000)
    ap.add_argument("--premio", type=float, default=100.0)
    ap.add_argument("--reserva", type=float, default=30_000.0)
    ap.add_argument("--grid", action="store_true", help="grade de sensibilidade vol x franquia")
    ap.add_argument("--breakeven", action="store_true", help="calcula prêmio p/ 60%% de sinistralidade")
    a = ap.parse_args()

    base = Params(n_clientes=a.clientes, premio_mensal=a.premio, reserva_inicial=a.reserva)

    cenarios = {
        "A) Base (todas as premissas)": base,
        "B) Sem seleção adversa nem risco moral": replace(
            base, sel_adversa_mu=0.0, sel_adversa_sigma=0.0, risco_moral=0.0),
        "C) Base, SEM hedge": replace(base, hedge_pct=0.0),
        "D) Base, sem dias de estresse correlacionados": replace(
            base, p_estresse=0.0, mult_estresse=1.0),
        "E) Franquia 10% (cobre só 'dia de fúria')": replace(base, franquia=0.10),
        "F) Cobertura 30% + teto mensal R$500": replace(
            base, cobertura=0.30, teto_mensal=500.0),
        "G) Prêmio R$200": replace(base, premio_mensal=200.0),
        "H) Reserva R$150k": replace(base, reserva_inicial=150_000.0),
        "I) Trader mais disciplinado (sigma 1%)": replace(base, sigma_dia=0.010),
        "J) Trader pior (sigma 2.5%, mu -0.2%)": replace(base, sigma_dia=0.025, mu_dia=-0.002),
    }

    print(f"\nPool: {base.n_clientes} clientes | capital R${base.capital:,.0f} | "
          f"{a.paths} caminhos x {MESES} meses | premissas = ILUSTRATIVAS\n")
    for nome, par in cenarios.items():
        print(fmt(nome, simular(par, n_paths=a.paths)))

    r = simular(base, n_paths=a.paths)
    print(f"\nFreq. de sinistro (cenário A): {r['freq_sinistro_cliente_dia']*100:.2f}% "
          f"dos dias-cliente | pior dia p95: R${r['pior_dia_p95']:,.0f}")

    if a.grid:
        print("\nSENSIBILIDADE: prêmio mensal de equilíbrio (sinistralidade 60%) por vol diária x franquia")
        sigs = [0.010, 0.015, 0.020, 0.025, 0.030]
        print(f"{'franquia':<10}" + "".join(f"sigma {x*100:.1f}%   " for x in sigs))
        for fr in (0.03, 0.05, 0.10):
            linha = f"{fr*100:>4.0f}%     "
            for sg in sigs:
                pe = premio_equilibrio(replace(base, sigma_dia=sg, franquia=fr), n_paths=60)
                linha += f"R${pe:>6,.0f}     "
            print(linha)

    if a.breakeven:
        pe = premio_equilibrio(base)
        print(f"\nPrêmio mensal p/ sinistralidade de 60% (cenário A): R${pe:,.0f}")


if __name__ == "__main__":
    main()
