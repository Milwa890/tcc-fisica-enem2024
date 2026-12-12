# ============================================================
# COMPARAÇÃO — BASE COMPLETA × PARTICIPANTES COM CÓDIGO DE ESCOLA
# Verificação dos treineiros (seção 4.5 e Tabela 8 do TCC). Rode no Colab depois da Etapa 0
# (precisa de PASTA_RAW). Lê o CSV direto, em blocos (~15–25 min).
# Usa o código de escola (CO_ESCOLA), preenchido pelo INEP só para matriculados
# nas etapas finais do ensino médio, como aproximação dos concluintes.
# ============================================================
import os, gc, numpy as np, pandas as pd, matplotlib.pyplot as plt

def localizar(nome):
    for candidato in [nome, f"Cópia de {nome}"]:
        caminho = os.path.join(PASTA_RAW, candidato)
        if os.path.isfile(caminho):
            return caminho
    raise FileNotFoundError(f"{nome} não encontrado em {PASTA_RAW}: {sorted(os.listdir(PASTA_RAW))}")

ARQ_RES = localizar("RESULTADOS_2024.csv")
ARQ_IT = localizar("ITENS_PROVA_2024.csv")
REGULARES = [1419, 1420, 1421, 1422]
FISICA = [91, 96, 99, 100, 101, 103, 106, 119, 121, 122, 127, 129, 130, 131, 132]
SAIDA = globals().get("PASTA_SAIDA", os.path.join(os.path.dirname(PASTA_RAW), "processed"))
os.makedirs(SAIDA, exist_ok=True)

# ---------- itens: gabarito, validade e mapa de cada caderno para o azul ----------
it = pd.read_csv(ARQ_IT, sep=";", encoding="latin1", low_memory=False)
it.columns = it.columns.str.strip()
it = it[(it.SG_AREA.str.strip() == "CN") & it.CO_PROVA.isin(REGULARES)].copy()
it["TX_GABARITO"] = it.TX_GABARITO.astype(str).str.strip().str.upper()
azul = it[it.CO_PROVA == 1419].sort_values("CO_POSICAO")
assert len(azul) == 45
ordem_itens = azul.CO_ITEM.to_numpy()
MAPA = {}
for cod, g in it.groupby("CO_PROVA"):
    pos = dict(zip(g.CO_ITEM, g.CO_POSICAO - 91))
    MAPA[int(cod)] = np.array([pos[i] for i in ordem_itens])
gab = np.frombuffer("".join(g if len(g) == 1 else "X" for g in azul.TX_GABARITO).encode(), dtype=np.uint8)
valida = (pd.to_numeric(azul.IN_ITEM_ABAN, errors="coerce").fillna(0).to_numpy() != 1) & np.isin(gab, list(b"ABCDE"))
Q_VAL = [q for q in FISICA if valida[q - 91]]
print("Itens válidos de CN:", int(valida.sum()), "| questões de Física válidas:", len(Q_VAL))

# ---------- leitura em blocos ----------
cab = [c.strip() for c in pd.read_csv(ARQ_RES, sep=";", encoding="latin1", nrows=0).columns]
EXTRA = [c for c in ("TP_DEPENDENCIA_ADM_ESC", "SG_UF_PROVA") if c in cab]
COLS = ["CO_PROVA_CN", "TP_PRESENCA_CN", "TP_PRESENCA_CH", "TP_PRESENCA_LC", "TP_PRESENCA_MT",
        "TX_RESPOSTAS_CN", "CO_ESCOLA"] + EXTRA
GRUPOS = ["Todos", "Com escola", "Sem escola"]
NIV = int(valida.sum())            # níveis 0..43
CONT = np.zeros((3, len(Q_VAL), NIV, 6), dtype=np.int64)   # 6 = A..E + branco/dupla
perfil = {c: [] for c in EXTRA if c == "SG_UF_PROVA"}
perfil_insc = {c: [] for c in EXTRA}   # inscritos com escola (antes de filtrar presença)
cod_alt = np.full(256, 5, dtype=np.int64)
for i, ch in enumerate(b"ABCDE"):
    cod_alt[ch] = i

leitor = pd.read_csv(ARQ_RES, sep=";", encoding="latin1", usecols=lambda c: c.strip() in COLS,
                     dtype={"TX_RESPOSTAS_CN": "string"}, chunksize=500_000, low_memory=False)
for n_bloco, b in enumerate(leitor, 1):
    b.columns = b.columns.str.strip()
    for c in EXTRA:
        perfil_insc[c].append(b.loc[b.CO_ESCOLA.notna(), c].fillna("—").astype(str).value_counts())
    pres = (b[["TP_PRESENCA_CN", "TP_PRESENCA_CH", "TP_PRESENCA_LC", "TP_PRESENCA_MT"]]
            .apply(pd.to_numeric, errors="coerce").eq(1).all(axis=1))
    b = b[pres & pd.to_numeric(b.CO_PROVA_CN, errors="coerce").isin(REGULARES)]
    tx = b.TX_RESPOSTAS_CN.fillna("").str.strip()
    b = b[tx.str.len() == 45]; tx = tx[tx.str.len() == 45]
    if len(b) == 0:
        continue
    bruto = np.frombuffer("".join(tx).encode("latin1"), dtype=np.uint8).reshape(len(b), 45)
    cod = pd.to_numeric(b.CO_PROVA_CN).astype(int).to_numpy()
    r = np.empty_like(bruto)
    for c, m in MAPA.items():
        sel = cod == c
        r[sel] = bruto[sel][:, m]
    certo = (r == gab) & valida
    total = certo.sum(axis=1)
    tem = b.CO_ESCOLA.notna().to_numpy()
    for gi, mask in enumerate([np.ones(len(b), bool), tem, ~tem]):
        for qi, q in enumerate(Q_VAL):
            j = q - 91
            nivel = (total - certo[:, j])[mask]
            alt = cod_alt[r[mask, j]]
            CONT[gi, qi] += np.bincount(nivel * 6 + alt, minlength=NIV * 6).reshape(NIV, 6)
    for c in [c for c in EXTRA if c == "SG_UF_PROVA"]:
        perfil[c].append(pd.crosstab(b[c].fillna("—"), np.where(tem, "Com escola", "Sem escola")))
    print(f"Bloco {n_bloco} processado")
    del b, bruto, r, certo; gc.collect()

# ---------- 1) acerto por questão nos três grupos ----------
gab_q = {q: chr(gab[q - 91]) for q in Q_VAL}
linhas = []
for qi, q in enumerate(Q_VAL):
    lin = {"Questao": q, "Gabarito": gab_q[q]}
    for gi, g in enumerate(GRUPOS):
        tot = CONT[gi, qi].sum(axis=0)
        pct = 100 * tot / tot.sum()
        lin[f"N {g}"] = int(tot.sum())
        lin[f"Acerto {g} (%)"] = pct["ABCDE".index(gab_q[q])]
        d = {a: pct[k] for k, a in enumerate("ABCDE") if a != gab_q[q]}
        top = max(d, key=d.get)
        lin[f"Distrator {g}"] = f"{top} ({d[top]:.1f}%)"
    lin["Dif. com − todos (p.p.)"] = lin["Acerto Com escola (%)"] - lin["Acerto Todos (%)"]
    linhas.append(lin)
comp = pd.DataFrame(linhas)
print("\nParticipantes:", {g: f"{int(CONT[gi, 0].sum()):,}" for gi, g in enumerate(GRUPOS)})
display(comp[["Questao", "Gabarito", "Acerto Todos (%)", "Acerto Com escola (%)", "Acerto Sem escola (%)",
              "Dif. com − todos (p.p.)", "Distrator Todos", "Distrator Com escola"]].style.format(precision=1))
from scipy.stats import spearmanr
rho = spearmanr(comp["Acerto Todos (%)"], comp["Acerto Com escola (%)"]).statistic
print(f"Spearman da ordem de dificuldade (todos × com escola): {rho:.3f}")

# ---------- 2) pico dos distratores do Quadro 2 ----------
CASOS = [(103, "C"), (132, "C"), (100, "D"), (99, "B"), (130, "B"), (130, "D"),
         (121, "D"), (91, "C"), (99, "C"), (132, "D")]
def curva(gi, q, alt):
    qi = Q_VAL.index(q); m = CONT[gi, qi]
    n = m.sum(axis=1); ok = n >= 1000
    return np.arange(NIV)[ok], 100 * m[ok, "ABCDE".index(alt)] / n[ok]
picos = []
for q, a in CASOS:
    lin = {"Distrator": f"{q} {a}"}
    for gi, g in enumerate(GRUPOS[:2]):
        x, y = curva(gi, q, a)
        lin[f"{g}: início"] = y[0]; lin[f"{g}: pico"] = y.max()
        lin[f"{g}: pico em (acertos)"] = int(x[y.argmax()]); lin[f"{g}: fim"] = y[-1]
    picos.append(lin)
picos = pd.DataFrame(picos)
display(picos.style.format(precision=1))

# ---------- 3) gráficos: curvas nos dois grupos ----------
fig, axes = plt.subplots(len(Q_VAL) // 2, 2, figsize=(11, 3.0 * (len(Q_VAL) // 2)), sharex=True, sharey=True)
destaque = {}
for q, a in CASOS:
    destaque.setdefault(q, []).append(a)
for ax, q in zip(axes.flat, Q_VAL):
    alts = [gab_q[q]] + destaque.get(q, [comp.set_index("Questao").loc[q, "Distrator Todos"][0]])
    for k, a in enumerate(alts):
        cor = "black" if a == gab_q[q] else ["tab:orange", "tab:blue"][min(k - 1, 1)]
        for gi, estilo in [(0, "-"), (1, "--")]:
            x, y = curva(gi, q, a)
            ax.plot(x, y, estilo, color=cor, lw=1.8 if a == gab_q[q] else 1.3,
                    label=f"{a}{' (gab.)' if a == gab_q[q] else ''} – {GRUPOS[gi]}")
    ax.set_title(f"Q{q}", fontsize=10); ax.grid(alpha=.3); ax.set_ylim(0, 100)
    ax.legend(fontsize=6.5, loc="upper left")
for ax in axes[-1]: ax.set_xlabel("Acertos nas demais questões de CN")
for ax in axes[:, 0]: ax.set_ylabel("Escolha (%)")
fig.suptitle("Linha cheia = base completa | tracejada = só participantes com código de escola", y=1.0)
plt.tight_layout()
plt.savefig(os.path.join(SAIDA, "comparacao_com_escola.png"), dpi=200, bbox_inches="tight")
plt.show()

# ---------- 4) concentração: perfil de quem tem e quem não tem escola ----------
print("\nPerfil dentro da base do TCC (% de cada grupo):")
tabs_perfil = {}
for c, partes in perfil.items():
    t = pd.concat(partes).groupby(level=0).sum()
    t = 100 * t / t.sum()
    tabs_perfil[c] = t
    print(f"\n{c}:")
    print(t.round(1).to_string())

# ---------- 5) concentração: inscritos com escola × concluintes declarados ----------
# Compara totais (sem ligar as bases): se quem tem código de escola estiver concentrado
# em certos estados ou redes, as proporções abaixo vão diferir dos concluintes declarados.
comp_conc = {}
try:
    ARQ_PART = localizar("PARTICIPANTES_2024.csv")
    cab_p = [c.strip() for c in pd.read_csv(ARQ_PART, sep=";", encoding="latin1", nrows=0).columns]
    cols_p = ["TP_ST_CONCLUSAO"] + [c for c in ("TP_ESCOLA", "SG_UF_PROVA") if c in cab_p]
    partes = {c: [] for c in cols_p[1:]}
    for bp in pd.read_csv(ARQ_PART, sep=";", encoding="latin1", usecols=lambda c: c.strip() in cols_p,
                          chunksize=500_000, low_memory=False):
        bp.columns = bp.columns.str.strip()
        bp = bp[pd.to_numeric(bp.TP_ST_CONCLUSAO, errors="coerce").eq(2)]
        for c in partes:
            partes[c].append(bp[c].fillna("—").astype(str).value_counts())
    def pct(lista):
        t = pd.concat(lista).groupby(level=0).sum()
        return 100 * t / t.sum()
    if "SG_UF_PROVA" in partes and "SG_UF_PROVA" in perfil_insc:
        uf = pd.DataFrame({"Concluintes declarados (%)": pct(partes["SG_UF_PROVA"]),
                           "Inscritos com escola (%)": pct(perfil_insc["SG_UF_PROVA"])}).fillna(0)
        uf["Diferença (p.p.)"] = uf.iloc[:, 1] - uf.iloc[:, 0]
        comp_conc["UF da prova"] = uf
        print("\nUF da prova — concluintes declarados × inscritos com código de escola:")
        print(uf.round(1).sort_values("Concluintes declarados (%)", ascending=False).to_string())
    if "TP_ESCOLA" in partes:
        print("\nTP_ESCOLA dos concluintes declarados (PARTICIPANTES):")
        print(pct(partes["TP_ESCOLA"]).round(1).to_string())
        print("(confira no dicionário: em geral 1 = não respondeu, 2 = pública, 3 = privada)")
    if "TP_DEPENDENCIA_ADM_ESC" in perfil_insc:
        print("\nRede da escola dos inscritos com código (RESULTADOS):")
        print(pct(perfil_insc["TP_DEPENDENCIA_ADM_ESC"]).round(1).to_string())
        print("(1 = federal, 2 = estadual, 3 = municipal, 4 = privada)")
except FileNotFoundError as e:
    print("PARTICIPANTES_2024.csv não encontrado; parte 5 pulada.", e)

# ---------- planilha ----------
ARQ_COMP = os.path.join(SAIDA, "comparacao_com_escola.xlsx")
with pd.ExcelWriter(ARQ_COMP) as w:
    comp.to_excel(w, sheet_name="Acerto por grupo", index=False)
    picos.to_excel(w, sheet_name="Picos dos distratores", index=False)
    for c, t in tabs_perfil.items():
        t.to_excel(w, sheet_name=f"Perfil {c}"[:31])
    for c, t in comp_conc.items():
        t.to_excel(w, sheet_name=f"Concentração {c}"[:31])
print("\nPlanilha:", ARQ_COMP)
try:
    from google.colab import files
    files.download(ARQ_COMP)
except Exception:
    pass
