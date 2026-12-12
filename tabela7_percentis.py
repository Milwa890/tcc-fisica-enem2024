# -*- coding: utf-8 -*-
"""
Tabela 7 do TCC: percentil em que ocorre o máximo de escolha de cada distrator
nas três réguas de desempenho (seção 4.5).

Para cada distrator, procura o nível de desempenho em que a escolha é máxima
(só entre os níveis com pelo menos mil participantes) e expressa a posição desse
nível em percentil: a porcentagem de participantes abaixo do nível, somada à metade
dos participantes do próprio nível (percentil do ponto médio do nível).
Percentil perto de 0: o distrator atrai mais os que menos acertaram;
perto de 100: os que mais acertaram.

Este script NÃO lê os microdados. Ele usa a planilha que o notebook grava em processed/:
  - curvas_distratores_ENEM2024.xlsx (abas "Regua 1 - nota TRI", "Regua 2 - acertos CN"
    e "Regua 3 - acertos Fisica")

Uso (no Colab, depois de rodar o notebook):
    !python tabela7_percentis.py "/content/drive/MyDrive/TCC Melissa/enem-fisica/processed"
O resultado é impresso e salvo em processed/tabela7_percentis.xlsx.
"""
import os, sys, math
import pandas as pd

PASTA = sys.argv[1] if len(sys.argv) > 1 else "processed"
ARQ = os.path.join(PASTA, "curvas_distratores_ENEM2024.xlsx")
MIN_PART = 1000

# Os dez distratores do Quadro 3 (sete questões com padrão definido)
DISTRATORES = [(103, "C"), (132, "C"), (100, "D"), (99, "B"), (130, "B"), (130, "D"),
               (121, "D"), (91, "C"), (99, "C"), (132, "D")]
REGUAS = [("Regua 2 - acertos CN", "Acertos_demais_itens", "Acertos nas demais questões de CN"),
          ("Regua 3 - acertos Fisica", "Acertos_demais_fisica", "Acertos nas demais questões de Física"),
          ("Regua 1 - nota TRI", "Nota_media_faixa", "Nota de CN pela TRI")]

abas = pd.read_excel(ARQ, sheet_name=None)

def percentil_do_maximo(aba, col_x, q, letra):
    d = abas[aba]
    d = d[d.Questao == q].sort_values(col_x).reset_index(drop=True)
    total = d.Participantes.sum()
    abaixo = d.Participantes.cumsum() - d.Participantes          # participantes nos níveis anteriores
    validos = d[d.Participantes >= MIN_PART]
    i = validos[letra].idxmax()                                   # nível com a maior escolha do distrator
    p = 100 * (abaixo[i] + d.Participantes[i] / 2) / total
    return math.floor(p + 0.5)                                    # arredondamento comum (0,5 para cima)

linhas = []
for q, letra in DISTRATORES:
    linha = {"Distrator": f"{q} {letra}"}
    for aba, col_x, nome in REGUAS:
        linha[nome] = percentil_do_maximo(aba, col_x, q, letra)
    linhas.append(linha)

tab = pd.DataFrame(linhas)
print(tab.to_string(index=False))
saida = os.path.join(PASTA, "tabela7_percentis.xlsx")
tab.to_excel(saida, index=False)
print("Tabela salva em", saida)
