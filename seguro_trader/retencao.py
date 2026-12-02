#!/usr/bin/env python3
"""
Cashback progressivo para reter o bom trader.

Simula 4 anos por cliente (mesmo trader ao longo do tempo) e compara:
  - cashback PLANO: percentual fixo das mensalidades do ano, para quem não sacou no ano
  - cashback PROGRESSIVO: o percentual sobe a cada ano consecutivo sem saque (sequência) e zera ao sacar

Mostra, por tipo de trader (tercis de volatilidade): resultado do cliente, margem da casa,
e quanto o churn do bom trader precisa cair para o progressivo se pagar.
Premissas ilustrativas (tiers.py). O efeito sobre o churn NÃO é modelado: é o ponto de equilíbrio.
"""
import numpy as np

import tiers as T

ANOS = 4
MESES = ANOS * 12
DIAS = T.DIAS


def dd_mensal(x, n, meses):
    x = x.reshape(n, meses, DIAS)
    E0 = np.concatenate([np.ones((n, meses, 1)), 1 + np.cumsum(x, axis=2)], axis=2)
    return np.clip((np.maximum.accumulate(E0, axis=2) - E0).max(axis=2), 0, 1)


def simular2(plano: T.Plano, n_paths=30, seed=51):
    """Versão final: devolve saques/ano e distribuição de sequência por tercil."""
    p_est, m_est = T.MERCADOS["normal"]
    mu, sigma = plano.mu - 0.0003, plano.sigma * 1.10
    rng = np.random.default_rng(seed)
    n = T.N
    lim = np.array([f[0] for f in plano.faixas])
    saq = np.array([f[1] for f in plano.faixas], dtype=float)
    saques = np.zeros((3, ANOS))
    dist = np.zeros((3, ANOS, 5))          # fração por sequência 0..4+ ao fim de cada ano
    for _ in range(n_paths):
        sig_i = sigma * rng.lognormal(0.0, T.SIGMA_DISP, size=(n, 1))
        est = rng.random(DIAS * MESES) < p_est
        m = np.where(est, m_est, 1.0)[None, :]
        e = rng.standard_t(T.T_DF, size=(n, DIAS * MESES)) / np.sqrt(T.T_DF / (T.T_DF - 2))
        pnl = mu + sig_i * m * e
        capped = np.maximum(pnl, -plano.stop)
        cumpre = rng.random(pnl.shape) < plano.compliance
        eff = np.where(cumpre, capped, pnl)
        viol = (eff < -1.2 * plano.stop).reshape(n, MESES, DIAS).sum(axis=2)
        dd = dd_mensal(eff, n, MESES)
        faixa = (dd[..., None] >= lim[None, None, :]).sum(axis=2)
        pedido = (faixa > 0) & (viol <= plano.viol_tol)
        pago = np.zeros((n, MESES))
        bloq = np.zeros(n, dtype=int)
        for mm in range(MESES):
            ok = pedido[:, mm] & (bloq <= 0)
            pago[:, mm] = np.where(ok, saq[np.clip(faixa[:, mm] - 1, 0, None)], 0.0)
            bloq = np.where(ok, plano.cooldown, bloq - 1)
        por_ano = pago.reshape(n, ANOS, 12).sum(axis=2)
        sem = por_ano == 0
        streak = np.zeros(n)
        seq = np.zeros((n, ANOS))
        for a in range(ANOS):
            streak = np.where(sem[:, a], streak + 1, 0)
            seq[:, a] = np.minimum(streak, 4)
        for j, idx in enumerate(np.array_split(np.argsort(sig_i[:, 0]), 3)):
            saques[j] += por_ano[idx].mean(axis=0)
            for a in range(ANOS):
                for s in range(5):
                    dist[j, a, s] += (seq[idx, a] == s).mean()
    return saques / n_paths, dist / n_paths


def ltv(margens, churn, horizonte=8):
    """Valor presente simples (sem desconto) da margem esperada ao longo de `horizonte` anos."""
    total, vivo = 0.0, 1.0
    for a in range(horizonte):
        total += vivo * margens[min(a, len(margens) - 1)]
        vivo *= 1 - churn
    return total


def churn_equilibrio(m_plano, m_prog, churn_plano):
    alvo = ltv(m_plano, churn_plano)
    lo, hi = 0.0, churn_plano          # LTV decresce com o churn: lo tem LTV alto, hi tem LTV baixo
    for _ in range(40):
        mid = (lo + hi) / 2
        if ltv(m_prog, mid) > alvo:
            lo = mid
        else:
            hi = mid
    return lo


def main():
    escadas = {  # percentual de cashback por ano consecutivo sem saque (1, 2, 3, 4+)
        T.PLANOS[1].nome: ([0.25] * 4, [0.25, 0.35, 0.45, 0.50]),
        T.PLANOS[2].nome: ([0.30] * 4, [0.30, 0.40, 0.50, 0.55]),
    }
    for pl in T.PLANOS[1:]:
        premio = T.precificar(pl, 60)
        ano = premio * 12
        saques, dist = simular2(pl)
        plano_pct, prog_pct = escadas[pl.nome]
        print("\n" + "=" * 100)
        print(f"{pl.nome} | mensalidade R${premio:.1f} (R${ano:,.0f}/ano) | cashback plano {plano_pct[0]:.0%} "
              f"vs progressivo {'/'.join(f'{p:.0%}' for p in prog_pct)} (anos 1/2/3/4+ sem saque)")
        print(f"  {'tipo de trader':<22}{'ano':>4}{'sem saque':>11}{'saques':>9}{'cash plano':>12}{'cash prog.':>12}"
              f"{'resultado plano':>17}{'resultado prog.':>17}{'margem plano':>14}{'margem prog.':>14}")
        res = {}
        for j, nome in enumerate(("1 mais disciplinado", "2 intermediário", "3 mais arriscado")):
            m_pl, m_pg = [], []
            cum_pl = cum_pg = 0.0
            for a in range(ANOS):
                d = dist[j, a]                                  # fração por sequência 0..4
                sem = d[1:].sum()
                cash_pl = sem * plano_pct[0] * ano
                cash_pg = sum(d[s] * prog_pct[s - 1] for s in range(1, 5)) * ano
                saq_a = saques[j, a]
                base = ano * (1 - T.OPEX - T.COMISSAO)
                marg_pl, marg_pg = base - saq_a - cash_pl, base - saq_a - cash_pg
                r_pl, r_pg = saq_a + cash_pl - ano, saq_a + cash_pg - ano
                cum_pl += r_pl
                cum_pg += r_pg
                m_pl.append(marg_pl)
                m_pg.append(marg_pg)
                print(f"  {nome if a == 0 else '':<22}{a+1:>4}{sem*100:10.0f}%{saq_a:9,.0f}{cash_pl:12,.0f}{cash_pg:12,.0f}"
                      f"{r_pl:+17,.0f}{r_pg:+17,.0f}{marg_pl:+14,.0f}{marg_pg:+14,.0f}")
            print(f"  {'':<22}{'4 anos':>4}{'':>11}{'':>9}{'':>12}{'':>12}{cum_pl:+17,.0f}{cum_pg:+17,.0f}"
                  f"{sum(m_pl):+14,.0f}{sum(m_pg):+14,.0f}")
            res[j] = (m_pl, m_pg, cum_pl, cum_pg)
        m_pl, m_pg, cum_pl, cum_pg = res[0]
        print("\n  PONTO DE EQUILÍBRIO (trader mais disciplinado, horizonte de 8 anos, margem do 4º ano mantida):")
        for c0 in (0.30, 0.40, 0.50):
            ce = churn_equilibrio(m_pl, m_pg, c0)
            print(f"    churn anual de {c0:.0%} no cashback plano => o progressivo se paga se o churn cair para "
                  f"{ce:.0%} ou menos (queda de {c0-ce:.0%} p.p.)")
        d4 = dist[0, 3]
        print(f"\n  Trader mais disciplinado no ano 4: sequência sem saque = 0 anos {d4[0]:.0%} | 1 ano {d4[1]:.0%} | "
              f"2 anos {d4[2]:.0%} | 3 anos {d4[3]:.0%} | 4 ou mais {d4[4]:.0%}")
        print("  ALTERNATIVA: desconto na mensalidade (preço por score) p/ o tercil mais disciplinado, cashback plano mantido")
        sem1 = dist[0, 0][1:].sum()
        for desc in (0.0, 0.15, 0.25, 0.40):
            p2 = ano * (1 - desc)
            cash = sem1 * plano_pct[0] * p2
            res_c = saques[0, 0] + cash - p2
            marg = p2 * (1 - T.OPEX - T.COMISSAO) - saques[0, 0] - cash
            print(f"    desconto {desc:>4.0%}: paga R${p2:,.0f} | resultado dele {res_c:+,.0f} | margem da casa {marg:+,.0f}")
        # custo médio para a casa (todos os tercis), ano 4
        custo_pl = np.mean([sum(dist[j, 3][s] for s in range(1, 5)) * plano_pct[0] * ano for j in range(3)])
        custo_pg = np.mean([sum(dist[j, 3][s] * prog_pct[s - 1] for s in range(1, 5)) * ano for j in range(3)])
        print(f"\n  Custo médio de cashback no ano 4 (todos os traders): plano R${custo_pl:,.0f} vs progressivo "
              f"R${custo_pg:,.0f} por cliente/ano (+R${custo_pg-custo_pl:,.0f}, {((custo_pg/custo_pl)-1)*100:.0f}%).")


if __name__ == "__main__":
    main()
