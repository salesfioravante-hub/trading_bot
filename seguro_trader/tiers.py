#!/usr/bin/env python3
"""
"Seguro do Trader" por tamanho de conta: R$1.000, R$5.000 e R$20.000.

Mecânica (igual nos 3 planos, parâmetros diferentes):
  * Gatilho: drawdown (pico->vale) dentro do mês, em % do capital declarado.
  * Saque por faixa: paga o valor FIXO da maior faixa atingida (não proporcional à perda).
  * Regra de risco: stop diário obrigatório. O pedido só vale se houver no máximo
    `viol_tol` dias do mês com perda acima de 1,2x o stop (verificável no extrato).
  * Intervalo entre saques (`cooldown` meses) e cashback no fim do ano sem saque.

TODOS os parâmetros de comportamento são PREMISSAS ILUSTRATIVAS.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace

import numpy as np

DIAS, MESES, N = 21, 12, 1000
T = DIAS * MESES
OPEX, COMISSAO, LR_ALVO = 0.15, 0.10, 0.55
T_DF, SIGMA_DISP = 4.0, 0.40


@dataclass(frozen=True)
class Plano:
    nome: str
    capital: float
    mu: float                 # edge diário médio (% capital)
    sigma: float              # vol diária mediana (% capital)
    stop: float               # stop diário obrigatório (% capital)
    faixas: tuple             # ((dd_min, saque_R$), ...) em ordem crescente
    cooldown: int             # meses sem novo saque após pagar
    cashback: float           # % dos prêmios devolvido no fim do ano sem saque
    compliance: float = 0.90  # prob. diária de respeitar o stop
    viol_tol: int = 1         # violações toleradas por mês
    premio: float = 0.0       # R$/mês (0 => calibrar)
    custo_saque: float = 1.0  # custo real por R$ nominal pago (1 = dinheiro; <1 = parte em crédito)


PLANOS = [
    Plano("PEQUENO R$1.000", 1_000, -0.003, 0.05, 0.04,
          ((0.20, 50), (0.30, 120), (0.40, 200)), cooldown=2, cashback=0.25),
    Plano("MÉDIO R$5.000", 5_000, -0.0015, 0.03, 0.025,
          ((0.15, 150), (0.20, 350), (0.25, 750)), cooldown=3, cashback=0.25),
    Plano("GRANDE R$20.000", 20_000, -0.0005, 0.02, 0.015,
          ((0.10, 500), (0.15, 1500), (0.20, 3000)), cooldown=3, cashback=0.30),
]

MERCADOS = {"normal": (0.08, 2.0), "crise": (0.20, 2.5)}


def _pnl(rng, mu, sigma, p_est, m_est):
    sig_i = sigma * rng.lognormal(0.0, SIGMA_DISP, size=(N, 1))
    est = rng.random(T) < p_est
    m = np.where(est, m_est, 1.0)[None, :]
    e = rng.standard_t(T_DF, size=(N, T)) / np.sqrt(T_DF / (T_DF - 2))
    return mu + sig_i * m * e


def _dd_mensal(x):
    x = x.reshape(N, MESES, DIAS)
    E0 = np.concatenate([np.ones((N, MESES, 1)), 1 + np.cumsum(x, axis=2)], axis=2)
    return np.clip((np.maximum.accumulate(E0, axis=2) - E0).max(axis=2), 0, 1)


def rodar(pl: Plano, premio: float, mercado="normal", pior_pop=False, n_paths=80,
          comp=None, seed=21):
    comp = pl.compliance if comp is None else comp
    p_est, m_est = MERCADOS[mercado]
    mu = pl.mu - 0.0003
    sigma = pl.sigma * 1.10
    if pior_pop:
        mu, sigma = mu * 1.5, sigma * 1.3
    rng = np.random.default_rng(seed)
    limites = np.array([f[0] for f in pl.faixas])
    saques = np.array([f[1] for f in pl.faixas], dtype=float)

    saque_cli_mes = np.empty(n_paths)
    sem_saque = np.empty(n_paths)
    margem = np.empty(n_paths)
    ruina = np.zeros(n_paths, dtype=bool)
    reserva_nec = np.empty(n_paths)
    freq_faixa = np.zeros((n_paths, len(limites)))
    negados = np.empty(n_paths)
    elegiveis = np.empty(n_paths)

    prem_total = N * premio
    fixo = prem_total * (OPEX + COMISSAO)

    for k in range(n_paths):
        pnl = _pnl(rng, mu, sigma, p_est, m_est)
        capped = np.maximum(pnl, -pl.stop)
        cumpre = rng.random(pnl.shape) < comp
        eff = np.where(cumpre, capped, pnl)
        viol = (eff < -1.2 * pl.stop).reshape(N, MESES, DIAS).sum(axis=2)   # dias violados
        dd = _dd_mensal(eff)                                               # (N, meses)
        faixa = (dd[..., None] >= limites[None, None, :]).sum(axis=2)      # 0..len
        valido = viol <= pl.viol_tol
        elegiveis[k] = (faixa > 0).sum()
        negados[k] = ((faixa > 0) & ~valido).sum()
        pedido = (faixa > 0) & valido

        # cooldown mensal
        pago = np.zeros((N, MESES))
        bloq = np.zeros(N, dtype=int)
        for m in range(MESES):
            ok = pedido[:, m] & (bloq <= 0)
            pago[:, m] = np.where(ok, saques[np.clip(faixa[:, m] - 1, 0, None)], 0.0)
            bloq = np.where(ok, pl.cooldown, bloq - 1)
            for j in range(len(limites)):
                freq_faixa[k, j] += (ok & (faixa[:, m] == j + 1)).sum()

        sem = (pago.sum(axis=1) == 0)
        cash = sem.sum() * pl.cashback * premio * MESES
        pago = pago * pl.custo_saque
        fluxo_mes = premio * N - fixo - pago.sum(axis=0)
        fluxo_mes = fluxo_mes.copy()
        fluxo_mes[-1] -= cash
        saldo = np.cumsum(fluxo_mes)
        reserva_nec[k] = max(0.0, -saldo.min())
        saque_cli_mes[k] = (pago.sum() + cash) / (N * MESES)
        sem_saque[k] = sem.mean()
        margem[k] = (saldo[-1]) / (N * MESES)
        ruina[k] = saldo.min() + prem_total < 0       # reserva = 1 mês de prêmios

    return {
        "custo_cli_mes": saque_cli_mes.mean(),
        "sem_saque": sem_saque.mean(),
        "margem": margem.mean(),
        "ruina": ruina.mean(),
        "reserva_p95": np.percentile(reserva_nec, 95),
        "freq_faixa": freq_faixa.mean(axis=0) / (N * MESES) * 100,   # % cliente-mês
        "neg_pct": negados.mean() / max(elegiveis.mean(), 1) * 100,
    }


def precificar(pl: Plano, n_paths=80) -> float:
    r = rodar(pl, premio=100.0, n_paths=n_paths)
    # custo = sinistros + cashback*P*sem_saque  => P = sinistros / (LR - cashback*sem_saque)
    cash_pct = pl.cashback * r["sem_saque"]
    sinistros = r["custo_cli_mes"] - cash_pct * 100.0     # remove cashback calculado com P=100
    return max(1.0, round(sinistros / (LR_ALVO - cash_pct), 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=80)
    a = ap.parse_args()
    print(f"Pool de {N} clientes por plano | prêmio calibrado p/ sinistralidade {LR_ALVO:.0%} "
          f"(opex {OPEX:.0%} + comissão {COMISSAO:.0%}) | reserva = 1 mês de prêmios\n")

    for pl in PLANOS:
        P = precificar(pl, a.paths)
        base = rodar(pl, P, n_paths=a.paths)
        print("=" * 96)
        print(f"{pl.nome} | stop diário {pl.stop:.1%} (R${pl.capital*pl.stop:,.0f}) | "
              f"prêmio R${P:,.1f}/mês = {P/pl.capital*100:.2f}% do capital/mês "
              f"({P*12/pl.capital*100:.1f}% ao ano)")
        print("  Tabela de saque (drawdown no mês, pico->vale):")
        for i, (dd, sq) in enumerate(pl.faixas):
            print(f"    ≥ {dd:.0%} (R${pl.capital*dd:,.0f}) => saque R${sq:,.0f} "
                  f"({sq/(pl.capital*dd)*100:.0f}% da perda mínima da faixa)  "
                  f"| freq. {base['freq_faixa'][i]:.2f}% dos clientes-mês")
        print(f"  Intervalo entre saques {pl.cooldown} meses | cashback {pl.cashback:.0%} dos prêmios "
              f"p/ quem fica {MESES} meses sem saque ({base['sem_saque']:.0%} dos clientes)")
        print(f"  Pedidos negados por violação do stop: {base['neg_pct']:.0f}% dos que atingiriam faixa")
        print("  Margem do escritório (R$/cliente/mês) e ruína (reserva = 1 mês de prêmios):")
        for nome, kw in {
            "base":                      dict(),
            "mercado em crise":          dict(mercado="crise"),
            "população pior":            dict(pior_pop=True),
            "pior pop + crise":          dict(pior_pop=True, mercado="crise"),
            "compliance 70% (stop)":     dict(comp=0.70),
        }.items():
            r = rodar(pl, P, n_paths=a.paths, **kw)
            print(f"    {nome:<24} margem {r['margem']:+7.2f}   ruína {r['ruina']*100:4.0f}%   "
                  f"reserva p95 R${r['reserva_p95']/1000:6.1f}k")
        margem_ano = base["margem"] * 12 * N
        print(f"  => com 1.000 clientes: margem ~R${margem_ano:,.0f}/ano; receita de prêmios "
              f"R${P*12*N:,.0f}/ano")


if __name__ == "__main__":
    main()
