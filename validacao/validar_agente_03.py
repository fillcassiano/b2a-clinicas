#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 03 — Autorizações (Clínicas).

NÃO importa o código do agente. Recalcula a classificação a partir de
autorizacoes.csv + convenios.csv (referência = maior data_solicitacao;
vencendo = pendente com limite <= referência + 2) e os documentos
faltantes (exigidos − enviados), e confere relatorio_autorizacoes.md,
inclusive contra o gabarito. Repetibilidade; falha limpa sem
autorizacoes.csv.

Uso: python3 validacao/validar_agente_03.py [--dados PASTA]
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def ler_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def docs(texto):
    return [d.strip() for d in (texto or "").split(";") if d.strip()]


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_autorizacoes.md"
    if not rel.exists():
        print("relatorio_autorizacoes.md não existe — rode o Agente 03 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    convenios = {l["convenio_id"]: l for l in ler_csv(dados / "convenios.csv")}
    auts = ler_csv(dados / "autorizacoes.csv")
    referencia = max(date.fromisoformat(l["data_solicitacao"]) for l in auts)

    esperado = {}
    for l in auts:
        if l["status"] == "liberada":
            classe = "liberada"
        elif l["status"] == "negada":
            classe = "negada"
        elif l["status"] == "aguardando_documento":
            classe = "aguardando_documento"
        elif date.fromisoformat(l["data_limite"]) <= referencia + timedelta(days=2):
            classe = "vencendo"
        else:
            classe = "pendente"
        falt = [d for d in docs(convenios[l["convenio_id"]]["documentos_exigidos"])
                if d not in docs(l["documentos_enviados"])]
        esperado[l["autorizacao_id"]] = (classe, falt)

    rotulo = {"vencendo": "VENCENDO — agir já", "pendente": "em acompanhamento",
              "liberada": "liberada", "negada": "NEGADA — equipe decide",
              "aguardando_documento": "aguardando documento"}
    linhas = {}
    for l in texto.splitlines():
        if l.startswith("| AU"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            linhas[c[0]] = c
    ok(len(linhas) == len(esperado), f"relatório tem {len(linhas)} solicitações")
    for aid, (classe, falt) in sorted(esperado.items()):
        if aid not in linhas:
            ok(False, f"{aid}: linha presente")
            continue
        c = linhas[aid]
        ok(c[6] == rotulo[classe], f"{aid}: situação == recálculo ({classe})")
        falt_rel = [] if c[7] == "—" else [x.strip() for x in c[7].split(",")]
        ok(falt_rel == falt, f"{aid}: documentos faltantes {falt_rel} == recálculo {falt}")
        ok(gab["autorizacoes_esperadas"][aid] == classe,
           f"{aid}: classe == gabarito")
    ok(gab["documentos_faltantes"] ==
       {a: f for a, (cl, f) in esperado.items() if f},
       "documentos faltantes == gabarito")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_03_autorizacoes.py"
        r1, r2 = tmp / "a1.md", tmp / "a2.md"
        for destino in (r1, r2):
            res = subprocess.run([sys.executable, str(agente), "--dados", str(dados),
                                  "--saida", str(destino)],
                                 capture_output=True, text=True)
            if res.returncode != 0:
                ok(False, f"agente rodou na repetibilidade ({res.stderr.strip()})")
                break
        else:
            ok(r1.read_bytes() == r2.read_bytes(), "repetibilidade: idênticas")
        copia = tmp / "dados"
        copia.mkdir()
        for f in dados.iterdir():
            if f.name != "autorizacoes.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "autorizacoes.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem autorizacoes.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
