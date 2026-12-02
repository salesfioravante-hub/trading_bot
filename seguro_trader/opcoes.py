#!/usr/bin/env python3
"""
Validação de estruturas de opções de BOVA11 para o Seguro do Trader.

Duas perguntas:
  1) HEDGE: qual estrutura reduz melhor o risco de cauda do pool (meses de sinistro alto)?
  2) RENDA ("rentabilidade fixa mensal dos prêmios"): butterfly / iron condor ajudam ou pioram?

Modelo conjunto: os MESMOS dias de estresse geram (a) volatilidade do BOVA11 e
(b) sinistros do pool (tiers.py). Opções precificadas por Black-Scholes com skew,
vol implícita = vol realizada do cenário x (1 + prêmio de vol). Vencimento mensal.

TUDO É PREMISSA ILUSTRATIVA. A mesa deve substituir por cotações reais.
"""
from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, replace

import numpy as np

import tiers as T

DIAS, MESES, N = T.DIAS, T.MESES, T.N
TT = DIAS * MESES
R_FREE = 0.13           # CDI/Selic (ilustrativo)
VRP = 0.15              # vol implícita = realizada x 1,15
SK_PUT, SK_CALL = 0.008, -0.001
EXEC_ABS = 0.0004       # 0,04% do notional por perna (spread de compra/venda)
ORCAMENTO_PCT = 0.10    # orçamento de risco mensal = 10% das mensalidades do pool

# BOVA11 diário (calibrado para ~20% a.a. no mercado "normal")
VOL_ANUAL_NORMAL = 0.20
MU_DIA, DRIFT_ESTRESSE = 0.0008, -0.005


def _cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(tipo, k, vol, t=1 / 12, s=100.0, r=R_FREE):
    d1 = (math.log(s / k) + (r + vol * vol / 2) * t) / (vol * math.sqrt(t))
    d2 = d1 - vol * math.sqrt(t)
    if tipo == "call":
        return s * _cdf(d1) - k * math.exp(-r * t) * _cdf(d2)
    return k * math.exp(-r * t) * _cdf(-d2) - s * _cdf(-d1)


def px(tipo, k, vol_real):
    base = vol_real * (1 + VRP)
    otm = (100 - k) if tipo == "put" else (k - 100)
    vol = max(0.08, base + (SK_PUT if tipo == "put" else SK_CALL) * max(otm, 0))
    return bs(tipo, k, vol) / 100.0                      # fração do notional


# ------------------------------------------------------------------ estruturas
# legs: (quantidade, tipo, strike em % do spot). qtd>0 comprada, <0 vendida.
ESTRUTURAS = {
    # ---- hedge (long convexidade / long vol)
    "H1 Put 95":                           [(1, "put", 95)],
    "H2 Put spread 95/85":                 [(1, "put", 95), (-1, "put", 85)],
    "H3 Put spread 100/90":                [(1, "put", 100), (-1, "put", 90)],
    "H4 Strangle comprado 95/105":         [(1, "put", 95), (1, "call", 105)],
    "H5 Straddle comprado 100":            [(1, "put", 100), (1, "call", 100)],
    "H6 Backspread 1x2 puts 97/88":        [(-1, "put", 97), (2, "put", 88)],
    # ---- renda / "prêmio mensal" (short vol)
    "Y1 Iron condor vendido 90/95-105/110": [(1, "put", 90), (-1, "put", 95), (-1, "call", 105), (1, "call", 110)],
    "Y2 Iron butterfly vendida 95/100/105": [(1, "put", 95), (-1, "put", 100), (-1, "call", 100), (1, "call", 105)],
    "Y3 Put credit spread 95/90":          [(-1, "put", 95), (1, "put", 90)],
    "Y4 Strangle vendido 95/105 (NU)":     [(-1, "put", 95), (-1, "call", 105)],
}


def pnl_unit(legs, R, vol_real):
    """P&L por R$1 de notional, no vencimento. R = retorno do BOVA11 no mês (array)."""
    st = 1.0 + R
    premio = 0.0
    exec_c = 0.0
    payoff = np.zeros_like(R)
    for q, tp, k in legs:
        p = px(tp, k, vol_real)
        premio += q * p
        exec_c += abs(q) * EXEC_ABS
        intr = np.maximum(k / 100 - st, 0) if tp == "put" else np.maximum(st - k / 100, 0)
        payoff += q * intr
    return payoff - premio - exec_c, premio


def limites(legs, vol_real):
    grade = np.linspace(-0.6, 0.8, 1401)
    pl, premio = pnl_unit(legs, grade, vol_real)
    return pl.max(), pl.min(), premio


# ------------------------------------------------------------ simulação conjunta
def simular_pool(plano: T.Plano, premio: float, mercado: str, pior_pop: bool,
                 n_paths: int, seed: int = 31, choque: bool = False):
    p_est, m_est = T.MERCADOS[mercado]
    mu = plano.mu - 0.0003
    sigma = plano.sigma * 1.10
    if pior_pop:
        mu, sigma = mu * 1.5, sigma * 1.3
    rng = np.random.default_rng(seed)

    limites_f = np.array([f[0] for f in plano.faixas])
    saques = np.array([f[1] for f in plano.faixas], dtype=float)
    sig_dia_b = VOL_ANUAL_NORMAL / math.sqrt(252) / math.sqrt(1 + 0.08 * (2.0 ** 2 - 1))

    claims = np.zeros((n_paths, MESES))
    cash_fim = np.zeros(n_paths)
    ret = np.zeros((n_paths, MESES))
    nst = np.zeros((n_paths, MESES))

    for k in range(n_paths):
        est = rng.random(TT) < p_est
        m = np.where(est, m_est, 1.0)[None, :]
        sig_i = sigma * rng.lognormal(0.0, T.SIGMA_DISP, size=(N, 1))
        e = rng.standard_t(T.T_DF, size=(N, TT)) / math.sqrt(T.T_DF / (T.T_DF - 2))
        pnl = mu + sig_i * m * e
        capped = np.maximum(pnl, -plano.stop)
        cumpre = rng.random(pnl.shape) < plano.compliance
        eff = np.where(cumpre, capped, pnl)
        viol = (eff < -1.2 * plano.stop).reshape(N, MESES, DIAS).sum(axis=2)
        dd = T._dd_mensal(eff)
        faixa = (dd[..., None] >= limites_f[None, None, :]).sum(axis=2)
        pedido = (faixa > 0) & (viol <= plano.viol_tol)
        pago = np.zeros((N, MESES))
        bloq = np.zeros(N, dtype=int)
        for mm in range(MESES):
            ok = pedido[:, mm] & (bloq <= 0)
            pago[:, mm] = np.where(ok, saques[np.clip(faixa[:, mm] - 1, 0, None)], 0.0)
            bloq = np.where(ok, plano.cooldown, bloq - 1)
        sem = (pago.sum(axis=1) == 0)
        cash_fim[k] = sem.sum() * plano.cashback * premio * MESES
        claims[k] = pago.sum(axis=0) * plano.custo_saque

        # BOVA11: mesmos dias de estresse
        eb = rng.standard_t(T.T_DF, size=TT) / math.sqrt(T.T_DF / (T.T_DF - 2))
        r_d = MU_DIA + sig_dia_b * np.where(est, m_est, 1.0) * eb + np.where(est, DRIFT_ESTRESSE, 0.0)
        ret[k] = np.prod(1 + r_d.reshape(MESES, DIAS), axis=1) - 1
        nst[k] = est.reshape(MESES, DIAS).sum(axis=1)
        if choque:                                   # 2%/mês: gap de mercado + saques x3
            sh = rng.random(MESES) < 0.02
            ret[k][sh] = -0.15 + 0.04 * rng.standard_normal(sh.sum())
            claims[k][sh] *= 3.0

    prem_total = N * premio
    base = np.tile(np.full(MESES, prem_total * (1 - T.OPEX - T.COMISSAO)), (n_paths, 1)) - claims
    base[:, -1] -= cash_fim
    vol_real = VOL_ANUAL_NORMAL * math.sqrt((1 + p_est * (m_est ** 2 - 1)) / (1 + 0.08 * 3))
    return {"base": base, "ret": ret, "nst": nst, "prem_total": prem_total, "vol_real": vol_real}


def metricas_pool(flows, reserva):
    saldo = reserva + np.cumsum(flows, axis=1)
    fim = flows.sum(axis=1)
    return {
        "ruina": (saldo.min(axis=1) < 0).mean() * 100,
        "p5": np.percentile(fim, 5),
        "media": fim.mean(),
        "res95": np.percentile(np.maximum(0.0, -(np.cumsum(flows, axis=1)).min(axis=1)), 95),
        "pior_mes": flows.min(axis=1).mean(),
    }


def avaliar(plano, premio, mercado, pior_pop, n_paths, choque=False, resseg_preco=None):
    sim = simular_pool(plano, premio, mercado, pior_pop, n_paths, choque=choque)
    reserva = sim["prem_total"]                         # 1 mês de mensalidades
    orcamento = ORCAMENTO_PCT * sim["prem_total"]
    vol_real = sim["vol_real"]
    prem_liq = sim["prem_total"] * (1 - T.OPEX - T.COMISSAO)
    out = {"sem overlay": metricas_pool(sim["base"], reserva)}
    stand = {}
    for nome, legs in ESTRUTURAS.items():
        gmax, gmin, premio_u = limites(legs, vol_real)
        R = sim["ret"].ravel()
        pl, _ = pnl_unit(legs, R, vol_real)
        est_m = sim["nst"].ravel() >= 3
        stand[nome] = {
            "premio_pct": premio_u * 100, "gmax": gmax * 100, "gmin": gmin * 100,
            "media": pl.mean() * 100, "p_lucro": (pl > 0).mean() * 100,
            "p_max": (pl >= 0.95 * gmax).mean() * 100 if gmax > 0 else 0.0,
            "p_perda_max": (pl <= 0.95 * gmin).mean() * 100,
            "media_estresse": pl[est_m].mean() * 100 if est_m.any() else float("nan"),
            "media_calmo": pl[~est_m].mean() * 100,
        }
        if "(NU)" in nome:
            continue
        notional = orcamento / abs(gmin)
        pl2, _ = pnl_unit(legs, sim["ret"], vol_real)
        out[nome] = metricas_pool(sim["base"] + notional * pl2, reserva)

    # alternativas que não são opções
    claims = prem_liq - sim["base"]                      # = sinistros (+ cashback no último mês)
    cap = 0.9 * sim["prem_total"]
    pagos = np.minimum(claims, cap)
    out["Z1 Teto agregado: saques <= 90% das mensalidades/mês"] = metricas_pool(prem_liq - pagos, reserva)
    out["Z1 Teto agregado: saques <= 90% das mensalidades/mês"]["meses_cortados"] = (claims > cap).mean() * 100
    anexo, limite = 1.0 * sim["prem_total"], 1.0 * sim["prem_total"]
    exc = np.clip(claims - anexo, 0, limite)
    custo = resseg_preco if resseg_preco is not None else 1.5 * exc.mean()
    out["Z2 Resseguro stop-loss (anexo 100%, limite 100%)"] = metricas_pool(sim["base"] + exc - custo, reserva)
    return out, stand, sim, custo


def sensibilidade():
    """Resultado mensal esperado (% do notional) de estruturas de renda e do hedge H3 conforme
    prêmio de vol, skew e retorno esperado do BOVA11. Distribuição mensal t(4), vol 20% a.a."""
    global VRP, SK_PUT
    rng = np.random.default_rng(5)
    e = rng.standard_t(T_DF_S, size=400_000) / math.sqrt(T_DF_S / (T_DF_S - 2))
    est = {k: v for k, v in ESTRUTURAS.items() if k[:2] in ("H3", "Y1", "Y2", "Y3")}
    v0, s0 = VRP, SK_PUT
    print("\nSENSIBILIDADE: resultado mensal médio (% do notional) | P(perda máx) entre parênteses")
    for ret_aa in (0.10, 0.16):
        drift = (1 + ret_aa) ** (1 / 12) - 1
        R = drift + VOL_ANUAL_NORMAL / math.sqrt(12) * e
        print(f"\n  BOVA11 retorno esperado {ret_aa:.0%} a.a. (CDI {R_FREE:.0%})")
        print(f"  {'VRP / skew put':<18}" + "".join(f"{k[:2]} {k[3:22]:<20}" for k in est))
        for vrp in (0.0, 0.15, 0.30):
            for sk in (0.004, 0.008):
                VRP, SK_PUT = vrp, sk
                linha = f"  {vrp:>4.0%} / {sk*100:.1f} pt     "
                for nome, legs in est.items():
                    pl, _ = pnl_unit(legs, R, VOL_ANUAL_NORMAL)
                    gmin = limites(legs, VOL_ANUAL_NORMAL)[1]
                    linha += f"{pl.mean()*100:+6.2f} ({(pl <= 0.95*gmin).mean()*100:3.0f}%)        "
                print(linha)
    VRP, SK_PUT = v0, s0


T_DF_S = 4.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sens", action="store_true")
    ap.add_argument("--paths", type=int, default=80)
    ap.add_argument("--plano", type=int, default=2, help="0 pequeno, 1 médio, 2 grande")
    a = ap.parse_args()
    if a.sens:
        sensibilidade()
        return
    plano = T.PLANOS[a.plano]
    premio = T.precificar(plano, 60)
    print(f"{plano.nome} | mensalidade R${premio:.1f} | 1.000 clientes | reserva = 1 mês de mensalidades "
          f"(R${N*premio/1000:,.0f}k) | orçamento de risco/mês = {ORCAMENTO_PCT:.0%} das mensalidades "
          f"(R${ORCAMENTO_PCT*N*premio/1000:,.1f}k)")

    resseg = None
    cenarios = (("NORMAL", "normal", False, False),
                ("PIOR POPULAÇÃO + CRISE", "crise", True, False),
                ("CHOQUE SISTÊMICO (2%/mês: BOVA11 −15%, saques x3)", "normal", False, True))
    for titulo, mercado, pior, choque in cenarios:
        out, stand, sim, custo = avaliar(plano, premio, mercado, pior, a.paths, choque, resseg)
        if resseg is None:
            resseg = custo                              # resseguro precificado no cenário normal
        print("\n" + "=" * 118)
        print(f"CENÁRIO {titulo} | vol realizada BOVA11 ~{sim['vol_real']:.0%} a.a. | opções a vol implícita +15%")
        print("\nPOOL (12 meses, R$ mil): ruína%, resultado médio, p5, reserva p95, pior mês médio")
        for nome, o in out.items():
            extra = f"  meses c/ corte {o['meses_cortados']:.1f}%" if "meses_cortados" in o else ""
            print(f"  {nome:<54} ruína {o['ruina']:5.1f}%  médio {o['media']/1e3:8.1f}  "
                  f"p5 {o['p5']/1e3:8.1f}  reserva95 {o['res95']/1e3:7.1f}  pior mês {o['pior_mes']/1e3:7.1f}{extra}")
        if titulo == "NORMAL":
            print(f"  (custo do resseguro: R${custo/1e3:.1f}k/mês, 1,5x a perda esperada)")
        print("\nESTRUTURA ISOLADA (% do notional, por mês)")
        print(f"  {'estrutura':<40}{'prêmio':>8}{'gMax':>7}{'gMin':>8}{'média':>8}{'P(lucro)':>10}{'P(máx)':>8}"
              f"{'P(perda máx)':>14}{'estresse':>10}{'calmo':>8}")
        for nome, st in stand.items():
            print(f"  {nome:<40}{st['premio_pct']:+8.2f}{st['gmax']:7.2f}{st['gmin']:8.2f}{st['media']:+8.2f}"
                  f"{st['p_lucro']:9.0f}%{st['p_max']:7.0f}%{st['p_perda_max']:13.0f}%"
                  f"{st['media_estresse']:+10.2f}{st['media_calmo']:+8.2f}")

    cdi = (1 + R_FREE) ** (1 / 12) - 1
    print(f"\nReferência: CDI a {R_FREE:.0%} a.a. = {cdi*100:.2f}% ao mês, sem risco de mercado.")


if __name__ == "__main__":
    main()
