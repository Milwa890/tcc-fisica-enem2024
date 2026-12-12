# -*- coding: utf-8 -*-
"""
Curvas de escolha das alternativas das 14 questões válidas de Física do ENEM 2024,
uma figura por questão, com legenda e a mesma cor e marcador para a mesma letra
em todos os gráficos (gabarito sempre em preto).

Régua: acertos nas demais questões de Ciências da Natureza (sem contar a própria
questão). Só entram os níveis com pelo menos mil participantes.

Este script NÃO lê os microdados. Ele usa a planilha que o notebook grava em processed/:
  - curvas_distratores_ENEM2024.xlsx (aba "Regua 2 - acertos CN")

Uso (no Colab, depois de rodar o notebook):
    !python curvas_com_legenda.py "/content/drive/MyDrive/TCC Melissa/enem-fisica/processed"
As figuras são salvas em processed/curvas_com_legenda/ (curva_<questão>_legenda.png).
"""
import os, sys
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

PASTA = sys.argv[1] if len(sys.argv) > 1 else "processed"
XLSX = os.path.join(PASTA, "curvas_distratores_ENEM2024.xlsx")
OUT = os.path.join(PASTA, "curvas_com_legenda")
os.makedirs(OUT, exist_ok=True)

GAB = {91: "B", 96: "C", 99: "D", 100: "C", 101: "A", 103: "E", 106: "D", 119: "B",
       121: "A", 122: "A", 127: "E", 130: "C", 131: "B", 132: "B"}
TIT = {91: "zona de deformação", 96: "centro de massa", 99: "efeito Doppler", 100: "mirascópio",
       101: "nível sonoro", 103: "aquecedor solar", 106: "raios X", 119: "composição de velocidades",
       121: "Calvin e o balanço", 122: "isolamento térmico", 127: "blindagem eletrostática",
       130: "ciclo de Otto", 131: "LED e resistores", 132: "lâmpadas em série"}
# mesma cor e marcador para a mesma letra em todos os gráficos
STY = {"A": ("#0072B2", "o"), "B": ("#D55E00", "s"), "C": ("#009E73", "^"),
       "D": ("#CC79A7", "v"), "E": ("#E69F00", "D")}
LET = "ABCDE"
MIN_PART = 1000

plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
                     "font.size": 21})

wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
linhas = list(wb["Regua 2 - acertos CN"].iter_rows(values_only=True))
cab = list(linhas[0])
iq, ip, ix = cab.index("Questao"), cab.index("Participantes"), cab.index("Acertos_demais_itens")
il = {L: cab.index(L) for L in LET}
rows = [r for r in linhas[1:] if r[ip] and r[ip] >= MIN_PART]

for q in sorted(GAB):
    rs = sorted([r for r in rows if r[iq] == q], key=lambda r: r[ix])
    x = [r[ix] for r in rs]
    ys = {L: [r[il[L]] for r in rs] for L in LET}
    g = GAB[q]
    fig, ax = plt.subplots(figsize=(7.2, 7.06), dpi=140)
    handles = []
    for L in LET:
        if L == g:
            continue
        col, mk = STY[L]
        ax.plot(x, ys[L], color=col, lw=3, marker=mk, markevery=3, ms=10, zorder=2)
        handles.append(Line2D([], [], color=col, lw=2.2, marker=mk, ms=7, label=L))
    ax.plot(x, ys[g], color="black", lw=6, zorder=3)
    handles.append(Line2D([], [], color="black", lw=6, label=f"{g} (gabarito)"))
    handles.sort(key=lambda h: h.get_label())
    ax.set_xlim(0, 45); ax.set_ylim(0, 100)
    ax.set_xticks(range(0, 50, 10))
    ax.set_xlabel("Acertos nas demais questões de CN")
    ax.set_ylabel("Escolha da alternativa (%)")
    ax.set_title(f"Q{q} – {TIT[q]}", fontsize=23)
    ax.grid(axis="y", color="#dddddd"); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=5,
              frameon=False, fontsize=18, handlelength=1.5, columnspacing=0.6)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"curva_{q}_legenda.png"))
    plt.close(fig)
    print(f"Questão {q}: gabarito {g}, níveis de {x[0]} a {x[-1]} acertos")

print("Figuras salvas em", OUT)
