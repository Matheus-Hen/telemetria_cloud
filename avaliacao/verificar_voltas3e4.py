#!/usr/bin/env python3
"""Verificações objetivas (sem anotação) das voltas independentes 3 e 4, com as voltas
6 e 9 como referência: tabela "Verificações objetivas nas voltas independentes" do TCC
(seção 5.8) e comparação com o recorte do freio da primeira versão (Apêndice A).

Uso: python avaliacao/verificar_voltas3e4.py
Lê saidas_ferramenta/volta_NN.csv, saidas_ferramenta/voltas.csv e
dados/serie_volta_NN_roi_original.csv; grava resultados_voltas3e4.json.
Requer pandas e numpy.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

PASTA = Path(__file__).resolve().parent
COMPRIMENTO_PISTA_M = 4563  # Fuji Speedway
FPS = 30
V = pd.read_csv(PASTA / "saidas_ferramenta" / "voltas.csv").set_index("volta")


def bordas(on, minoff=15):
    e, last = [], -999
    for k in range(1, len(on)):
        if on[k] and not on[k - 1]:
            if k - last > minoff:
                e.append(k)
        if on[k]:
            last = k
    return e


R = {}
for v in (3, 4, 6, 9):
    d = pd.read_csv(PASTA / "saidas_ferramenta" / f"volta_{v:02d}.csv")
    o = pd.read_csv(PASTA / "dados" / f"serie_volta_{v:02d}_roi_original.csv")
    assert (d.quadro.values == o.quadro_video.values).all()
    fo = np.minimum(100, 100 * o.px_freio_roi_original / o.px_freio_roi_original.max())
    fr = d.freio_pct.values
    ar = d.acelerador_pct.values
    r = {"n": len(d), "ocr": d.ocr_status.value_counts().to_dict()}
    r["px_max_orig"] = int(o.px_freio_roi_original.max())
    r["px_max_rev"] = int(d.px_freio.max())
    r["p99_rev"] = float(np.percentile(d.px_freio, 99))
    r["freio_on_orig"] = int((fo >= 5).sum())
    r["espurios_orig"] = int(((fo >= 5) & (d.px_freio == 0)).sum())
    r["perdidos_orig"] = int(((fr >= 5) & (fo < 5)).sum())
    r["freio_on_rev"] = int((fr >= 5).sum())
    r["concord_presenca"] = round(100 * ((fo >= 5) == (fr >= 5)).mean(), 2)
    r["prec_orig_vs_rev"] = round(100 * ((fo >= 5) & (fr >= 5)).sum() / (fo >= 5).sum(), 1)
    pl = fr >= 90
    r["mediana_plena_orig"] = round(float(np.median(fo[pl])), 1)
    r["mediana_plena_rev"] = round(float(np.median(fr[pl])), 1)
    r["acel_on"] = int((ar >= 5).sum())
    r["sobrep"] = round(100 * ((ar > 10) & (fr > 10)).mean(), 2)
    sp = d.velocidade_kmh.values
    r["vmax"] = int(sp.max())
    r["vmin"] = int(sp[sp > 0].min())
    r["dv_max"] = int(np.abs(np.diff(sp)).max())
    x = d.distancia_m.values
    r["dist"] = round(float(x[-1]), 2)
    r["erro_m"] = round(float(x[-1] - COMPRIMENTO_PISTA_M), 2)
    r["erro_pct"] = round(100 * (x[-1] - COMPRIMENTO_PISTA_M) / COMPRIMENTO_PISTA_M, 3)
    th = V.loc[v, "tempo_hud_s"]
    tv = len(d) / FPS
    r["tempo_hud"] = th
    r["tempo_video"] = round(tv, 3)
    r["dif_ms"] = round(1000 * (tv - th), 0)
    r["dif_q"] = round((tv - th) * FPS, 1)
    r["dist_aj"] = round(float(x[-1] - (tv - th) * sp[-1] / 3.6), 2)
    r["erro_aj_pct"] = round(100 * (r["dist_aj"] - COMPRIMENTO_PISTA_M) / COMPRIMENTO_PISTA_M, 3)
    er = bordas(fr >= 5)
    r["onsets_rev"] = [(int(k), round(float(x[k]), 0)) for k in er]
    allo = [k for k in range(1, len(fo)) if fo[k] >= 5 and fo[k - 1] < 5]
    dd = []
    for k in er:
        c = [j for j in allo if abs(j - k) <= 15]
        dd.append(min(c, key=lambda j: abs(j - k)) - k if c else None)
    r["onset_orig_minus_rev_q"] = dd
    R[v] = r

json.dump(R, open(PASTA / "resultados_voltas3e4.json", "w"), indent=1, ensure_ascii=False,
          default=lambda o: o.item() if hasattr(o, "item") else str(o))
for v, r in R.items():
    print(v, r)
