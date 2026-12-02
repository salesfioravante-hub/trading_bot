#!/usr/bin/env python3
"""
Quem sustenta o pote? Resultado por tipo de trader (tercis de volatilidade diária).

Para cada plano: mensalidade paga, saques recebidos, cashback e margem da casa,
por tercil de trader (1 = mais disciplinado, 3 = mais arriscado).
Premissas ilustrativas (tiers.py). Rodar: python3 segmentos.py
"""
import numpy as np

import tiers as T


def segmentos(plano: T.Plano, n_paths: int = 80, seed: int = 41):
    premio = T.precificar(plano, 60)
    p_est, m_est = T.MERCADOS["normal"]
    mu, sigma = plano.mu - 0.0003, plano.sigma * 1.10
    rng = np.random.default_rng(seed)
    lim = np.array([f[0] for f in plano.faixas])
    saq = np.array([f[1] for f in plano.faixas], dtype=float)
    acc = {k: np.zeros(3) for k in ("sinistros", "cashback", "sem", "sig")}

    for _ in range(n_paths):
        sig_i = sigma * rng.lognormal(0.0, T.SIGMA_DISP, size=(T.N, 1))
        est = rng.random(T.T) < p_est
        m = np.where(est, m_est, 1.0)[None, :]
        e = rng.standard_t(T.T_DF, size=(T.N, T.T)) / np.sqrt(T.T_DF / (T.T_DF - 2))
        pnl = mu + sig_i * m * e
        capped = np.maximum(pnl, -plano.stop)
        cumpre = rng.random(pnl.shape) < plano.compliance
        eff = np.where(cumpre, capped, pnl)
        viol = (eff < -1.2 * plano.stop).reshape(T.N, T.MESES, T.DIAS).sum(axis=2)
        dd = T._dd_mensal(eff)
        faixa = (dd[..., None] >= lim[None, None, :]).sum(axis=2)
        pedido = (faixa > 0) & (viol <= plano.viol_tol)
        pago = np.zeros((T.N, T.MESES))
        bloq = np.zeros(T.N, dtype=int)
        for mm in range(T.MESES):
            ok = pedido[:, mm] & (bloq <= 0)
            pago[:, mm] = np.where(ok, saq[np.clip(faixa[:, mm] - 1, 0, None)], 0.0)
            bloq = np.where(ok, plano.cooldown, bloq - 1)
        sem = pago.sum(axis=1) == 0
        for j, idx in enumerate(np.array_split(np.argsort(sig_i[:, 0]), 3)):
            acc["sinistros"][j] += pago[idx].sum() / len(idx)
            acc["cashback"][j] += sem[idx].mean() * plano.cashback * premio * T.MESES
            acc["sem"][j] += sem[idx].mean()
            acc["sig"][j] += sig_i[idx].mean()

    r = {k: v / n_paths for k, v in acc.items()}
    ano = premio * T.MESES
    print(f"\n{plano.nome} | mensalidade R${premio:.1f} (R${ano:,.0f}/ano) | cashback {plano.cashback:.0%} p/ quem não saca")
    print(f"  {'tipo de trader':<22}{'vol diária':>11}{'sem saque 12m':>15}{'saques/ano':>12}{'cashback/ano':>14}"
          f"{'recebe − paga':>15}{'margem casa':>13}")
    for j, nome in enumerate(("1 mais disciplinado", "2 intermediário", "3 mais arriscado")):
        recebe = r["sinistros"][j] + r["cashback"][j]
        margem = ano * (1 - T.OPEX - T.COMISSAO) - recebe
        print(f"  {nome:<22}{r['sig'][j]*100:10.1f}%{r['sem'][j]*100:14.0f}%{r['sinistros'][j]:12,.0f}"
              f"{r['cashback'][j]:14,.0f}{recebe - ano:+15,.0f}{margem:+13,.0f}")


if __name__ == "__main__":
    for pl in T.PLANOS[1:]:
        segmentos(pl)
    print("\n'recebe − paga' = saques + cashback − mensalidades do ano (R$ por cliente).")
    print("'margem casa' = mensalidades − opex/comissão − saques − cashback.")
