#!/usr/bin/env python3
"""
Comparação de DESENHOS de produto para o "Seguro do Trader".

Lógica: o escritório precifica com premissas "normais" (população média,
mercado normal) e depois a realidade vem pior ou melhor. Mostramos a margem do
escritório e a prob. de ruína em cada combinação população x mercado.

TODOS os números de comportamento são PREMISSAS ILUSTRATIVAS. Substitua pelos
dados reais dos seus alunos.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace

import numpy as np

DIAS_MES, MESES = 21, 12
T = DIAS_MES * MESES

# ----------------------------------------------------------------- premissas
POPULACOES = {                    # (mu_dia, sigma_dia) do P&L diário em % do capital
    "disciplinado": (-0.0005, 0.010),
    "médio":        (-0.0010, 0.015),
    "ruim":         (-0.0020, 0.025),
}
MERCADOS = {                      # (p_dia_estresse, mult_vol_no_estresse)
    "calmo":  (0.03, 1.5),
    "normal": (0.08, 2.0),
    "crise":  (0.20, 2.5),
}
CAPITAL = 10_000.0
N = 1000
RESERVA = 30_000.0
OPEX, COMISSAO = 0.15, 0.10
LR_ALVO = 0.55                    # sinistralidade-alvo => 20% de margem sobre o prêmio
SIGMA_DISP, T_DF = 0.40, 4.0


@dataclass(frozen=True)
class Produto:
    nome: str
    trigger: float                 # perda diária (% capital) que dispara
    tipo: str                      # 'prop' = % da perda acima do trigger | 'fixo' = valor fixo
    cobertura: float = 0.5         # só 'prop'
    teto_sinistro: float = 500.0   # só 'prop'
    teto_mensal: float = 1000.0    # só 'prop'
    valor_fixo: float = 0.0        # só 'fixo'
    cooldown_dias: int = 0         # dias sem novo sinistro após pagar
    custo_pagamento: float = 1.0   # custo real p/ o escritório por R$ nominal pago
    risco_moral: float = 0.0       # sigma adicional do segurado
    sel_adversa: float = 1.0       # 1 = total; 0.5 = metade (score de risco + recusa)


PRODUTOS = [
    Produto("A) Reembolso proporcional da perda diária", trigger=0.05, tipo="prop",
            risco_moral=0.15, sel_adversa=1.0),
    Produto("B) Benefício FIXO 'dia de fúria' (R$300, 1 por trimestre)", trigger=0.08,
            tipo="fixo", valor_fixo=300.0, cooldown_dias=63, risco_moral=0.0, sel_adversa=0.5),
    Produto("C) Benefício EM CRÉDITO (R$600 nominal, custo 12%)", trigger=0.05,
            tipo="fixo", valor_fixo=600.0, cooldown_dias=21, custo_pagamento=0.20 * 0.60,
            risco_moral=0.0, sel_adversa=0.5),
    Produto("C2) Crédito R$600 nominal, gatilho 8%, 1 por trimestre", trigger=0.08,
            tipo="fixo", valor_fixo=600.0, cooldown_dias=63, custo_pagamento=0.20 * 0.60,
            risco_moral=0.0, sel_adversa=0.5),
]


def pnl_matriz(rng, mu, sigma, p_est, m_est, n=N):
    sig_i = sigma * rng.lognormal(0.0, SIGMA_DISP, size=(n, 1))
    estresse = rng.random(T) < p_est
    m = np.where(estresse, m_est, 1.0)[None, :]
    eps = rng.standard_t(T_DF, size=(n, T)) / np.sqrt(T_DF / (T_DF - 2))
    return mu + sig_i * m * eps, estresse


def aplicar_cooldown(cand: np.ndarray, k: int) -> np.ndarray:
    if k <= 0:
        return cand
    out = np.zeros_like(cand)
    bloq = np.zeros(cand.shape[0], dtype=int)
    for d in range(cand.shape[1]):
        ok = cand[:, d] & (bloq <= 0)
        out[:, d] = ok
        bloq = np.where(ok, k, bloq - 1)
    return out


def rodar(prod: Produto, pop: str, mercado: str, premio: float, n_paths: int, seed: int = 11):
    mu0, sg0 = POPULACOES[pop]
    p_est, m_est = MERCADOS[mercado]
    # quem compra é pior que a população (parcialmente mitigado por score de risco)
    mu = mu0 - 0.0005 * prod.sel_adversa
    sigma = sg0 * (1 + 0.20 * prod.sel_adversa) * (1 + prod.risco_moral)

    rng = np.random.default_rng(seed)
    prem_mes_total = N * premio
    fixo_mes = prem_mes_total * (OPEX + COMISSAO)
    custo_cli_mes = np.empty(n_paths)
    margem_mes_cli = np.empty(n_paths)
    ruina = np.zeros(n_paths, dtype=bool)
    pior_dia = np.empty(n_paths)
    freq_ano = np.empty(n_paths)

    for k in range(n_paths):
        pnl, _ = pnl_matriz(rng, mu, sigma, p_est, m_est)
        perda = -pnl - prod.trigger                                  # >0 => dispara
        cand = aplicar_cooldown(perda > 0, prod.cooldown_dias)
        if prod.tipo == "prop":
            nominal = np.minimum(prod.cobertura * np.maximum(perda, 0) * CAPITAL, prod.teto_sinistro)
            nominal = nominal * cand
            pm = nominal.reshape(N, MESES, DIAS_MES)
            soma = pm.sum(axis=2, keepdims=True)
            f = np.where(soma > prod.teto_mensal, prod.teto_mensal / np.maximum(soma, 1e-9), 1.0)
            nominal = (pm * f).reshape(N, T)
        else:
            nominal = cand * prod.valor_fixo
        sin_dia = nominal.sum(axis=0) * prod.custo_pagamento

        fluxo = -sin_dia
        fluxo = fluxo.copy()
        for mes in range(MESES):
            fluxo[mes * DIAS_MES] += prem_mes_total - fixo_mes
        saldo = RESERVA + np.cumsum(fluxo)
        ruina[k] = saldo.min() < 0
        custo_cli_mes[k] = sin_dia.sum() / (N * MESES)
        margem_mes_cli[k] = (saldo[-1] - RESERVA) / (N * MESES)
        pior_dia[k] = sin_dia.max() / prem_mes_total
        freq_ano[k] = cand.sum() / N / MESES * 12
    return {
        "custo_cli_mes": custo_cli_mes.mean(),
        "margem_cli_mes": margem_mes_cli.mean(),
        "ruina": ruina.mean(),
        "pior_dia": np.percentile(pior_dia, 95),
        "sin_cli_ano": freq_ano.mean(),
    }


def precificar(prod: Produto, n_paths: int) -> float:
    """Prêmio = custo esperado (população média, mercado normal) / LR_ALVO."""
    c = rodar(prod, "médio", "normal", premio=100.0, n_paths=n_paths)["custo_cli_mes"]
    return max(1.0, round(c / LR_ALVO))


# ------------------------------------------------- D) paramétrico (mercado)
def parametrico(n_paths=4000, limite=1000.0, a=0.05, b=0.08, vrp=0.30, seed=5):
    """
    Paga até R$ `limite` por semana em que o IBOV cai entre a% e b% (rampa).
    Réplica exata por put spread (comprado a (1+vrp) do valor justo: prêmio de vol,
    skew e spread). Sem risco moral, sem fraude de P&L.
    """
    rng = np.random.default_rng(seed)
    vols_d = {"calmo": 0.010, "normal": 0.013, "crise": 0.022}   # vol diária do IBOV
    def payout(r):
        return limite * np.clip((-r - a) / (b - a), 0, 1)

    def semanal(sd, size):
        e = rng.standard_t(T_DF, size=size) / np.sqrt(T_DF / (T_DF - 2))
        return -0.0 + sd * np.sqrt(5) * e

    sem_ano = 52
    ep_normal = payout(semanal(vols_d["normal"], 400_000)).mean()
    premio = ep_normal * (1 + vrp) * sem_ano / 12 / LR_ALVO
    out = {}
    for nome, sd in vols_d.items():
        ep = payout(semanal(sd, 400_000)).mean()
        custo_hedge_mes = ep * (1 + vrp) * sem_ano / 12
        margem_hedgeado = premio * (1 - OPEX - COMISSAO) - custo_hedge_mes
        # sem hedge: caminhos reais por apólice (risco 100% correlacionado)
        pay = payout(semanal(sd, (n_paths, sem_ano)))
        fluxo_sem = premio * 12 / sem_ano * (1 - OPEX - COMISSAO) - pay
        saldo = (RESERVA / N) + np.cumsum(fluxo_sem, axis=1)
        premio_rep = custo_hedge_mes / LR_ALVO * 1.0
        out[nome] = {
            "premio_rep": premio_rep,
            "margem_rep": premio_rep * (1 - OPEX - COMISSAO) - custo_hedge_mes,
            "ep_sem": ep, "margem_hedgeado": margem_hedgeado,
            "margem_sem_hedge": fluxo_sem.sum(axis=1).mean() / 12,
            "p5_sem_hedge_ano": np.percentile(saldo[:, -1] - RESERVA / N, 5),
            "ruina_sem_hedge": (saldo.min(axis=1) < 0).mean(),
            "freq_pagto": (pay > 0).mean(),
        }
    return premio, limite, out


def tabela(titulo, dados, fmt):
    print(f"\n  {titulo}")
    print(f"  {'':<14}" + "".join(f"{m:>11}" for m in MERCADOS))
    for pop in POPULACOES:
        print(f"  {pop:<14}" + "".join(f"{fmt(dados[(pop, m)]):>11}" for m in MERCADOS))


def lancamento(leads=5000, conv=0.02, ticket=1500.0, uplift_rel=0.15,
               custo_cli_ano=0.0, reembolso=0.07):
    base = leads * conv
    extra = base * uplift_rel
    receita_extra = extra * ticket * (1 - reembolso)
    custo = (base + extra) * custo_cli_ano
    # uplift que paga o custo do benefício
    u_be = (base * custo_cli_ano) / max(1e-9, base * (ticket * (1 - reembolso) - custo_cli_ano))
    return receita_extra, custo, u_be


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=60)
    a = ap.parse_args()

    print(f"\nPool de {N} clientes | capital R${CAPITAL:,.0f} | reserva R${RESERVA:,.0f} | "
          f"sinistralidade-alvo {LR_ALVO:.0%} | opex {OPEX:.0%} + comissão {COMISSAO:.0%}")
    print("Prêmio fixado na premissa população=médio/mercado=normal; reais variam.\n")

    resumo = {}
    for prod in PRODUTOS:
        premio = precificar(prod, a.paths)
        res = {(p, m): rodar(prod, p, m, premio, a.paths) for p in POPULACOES for m in MERCADOS}
        resumo[prod.nome] = (premio, res)
        print("=" * 92)
        print(f"{prod.nome}\n  Prêmio necessário: R${premio:,.0f}/mês por cliente")
        tabela("Margem do escritório (R$/cliente/mês, após opex e comissão)", res,
               lambda r: f"{r['margem_cli_mes']:+.0f}")
        tabela("Probabilidade de ruína em 12 meses", res, lambda r: f"{r['ruina']*100:.0f}%")
        tabela("Sinistros por cliente/ano", res, lambda r: f"{r['sin_cli_ano']:.2f}")

    premio, lim, out = parametrico()
    print("=" * 92)
    print(f"D) Paramétrico de mercado (queda semanal do IBOV 5%→8%, limite R${lim:,.0f})")
    print(f"  Prêmio necessário: R${premio:,.0f}/mês por R${lim:,.0f} de limite")
    print(f"  {'mercado':<9}{'freq.pagto':>11}{'margem c/ hedge':>17}{'margem s/ hedge':>17}"
          f"{'p5 ano s/hedge':>16}{'ruína s/hedge':>15}{'prêmio reprec.':>16}{'margem reprec.':>16}")
    for m, o in out.items():
        print(f"  {m:<9}{o['freq_pagto']*100:>10.1f}%{o['margem_hedgeado']:>+16.1f}"
              f"{o['margem_sem_hedge']:>+17.1f}{o['p5_sem_hedge_ano']:>+16.0f}"
              f"{o['ruina_sem_hedge']*100:>14.0f}%{o['premio_rep']:>15.0f}{o['margem_rep']:>+16.1f}")

    print("\n" + "=" * 92)
    print("Lançamento: benefício em CRÉDITO (produto C) como bônus de um curso/mentoria")
    for prod_l in (PRODUTOS[2], PRODUTOS[3]):
      custo_ano = resumo[prod_l.nome][1][("médio", "normal")]["custo_cli_mes"] * 12
      print(f"  {prod_l.nome}")
      for ticket in (997.0, 1997.0):
        re, co, ube = lancamento(ticket=ticket, custo_cli_ano=custo_ano)
        print(f"    ticket R${ticket:,.0f}: custo do bônus/aluno/ano R${custo_ano:,.0f} | "
              f"uplift de conversão que se paga sozinho: {ube*100:.1f}% "
              f"(ex.: +15% => receita extra R${re:,.0f} vs custo R${co:,.0f}; 5.000 leads, conv. 2%)")


if __name__ == "__main__":
    main()
