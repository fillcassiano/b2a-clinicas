#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 01 — Confirmação e Risco de Falta (Clínicas).

NÃO importa o código do agente. Recalcula o risco a partir de agenda.csv
e pacientes.csv (regra documentada) e confere o relatorio_confirmacao.md:
conjuntos por risco == recálculo e == gabarito; vagos == gabarito;
repetibilidade; falha limpa sem agenda.csv.

Uso: python3 validacao/validar_agente_01.py [--dados PASTA]
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def ler_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def secao(texto, titulo):
    if titulo not in texto:
        return ""
    return texto.split(titulo, 1)[1].split("\n## ", 1)[0]


def linhas(sec):
    out = []
    for l in sec.splitlines():
        if l.startswith("|") and "---" not in l:
            out.append([c.strip() for c in l.strip().strip("|").split("|")])
    return out


def risco_de(conf, faltas):
    if conf == "sem_resposta" and faltas >= 2:
        return "ALTO"
    if conf == "pendente" or (conf == "sem_resposta" and faltas == 1):
        return "MÉDIO"
    return "BAIXO"


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_confirmacao.md"
    if not rel.exists():
        print("relatorio_confirmacao.md não existe — rode o Agente 01 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    pacientes = {l["paciente_id"]: int(l["faltas_anteriores"])
                 for l in ler_csv(dados / "pacientes.csv")}
    agenda = ler_csv(dados / "agenda.csv")
    dia = max(date.fromisoformat(l["data"]) for l in agenda)

    esperado = {"ALTO": set(), "MÉDIO": set(), "BAIXO": set()}
    vagos_esp = set()
    for l in agenda:
        if date.fromisoformat(l["data"]) != dia:
            continue
        if l["confirmacao"] == "vago" or not l["paciente_id"]:
            vagos_esp.add(l["consulta_id"])
        else:
            esperado[risco_de(l["confirmacao"], pacientes[l["paciente_id"]])].add(l["consulta_id"])

    tab = linhas(secao(texto, "## Consultas do dia"))
    rel_risco = {"ALTO": set(), "MÉDIO": set(), "BAIXO": set()}
    for c in tab:
        if c[0] != "Consulta":
            rel_risco[c[7]].add(c[0])
    for nivel in ("ALTO", "MÉDIO", "BAIXO"):
        ok(rel_risco[nivel] == esperado[nivel],
           f"risco {nivel}: relatório {sorted(rel_risco[nivel])} == recálculo")
    gab_risco = {"ALTO": set(), "MÉDIO": set(), "BAIXO": set()}
    for cid, nivel in gab["risco"].items():
        gab_risco[nivel].add(cid)
    for nivel in ("ALTO", "MÉDIO"):
        ok(rel_risco[nivel] == gab_risco[nivel],
           f"risco {nivel} == gabarito ({sorted(gab_risco[nivel])})")
    vagos_rel = {c[0] for c in linhas(secao(texto, "## Horários vagos"))
                 if c[0] != "Consulta"}
    ok(vagos_rel == vagos_esp == set(gab["vagos"]),
       f"vagos == gabarito ({sorted(vagos_rel)})")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_01_confirmacao.py"
        r1, r2 = tmp / "c1.md", tmp / "c2.md"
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
            if f.name != "agenda.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "agenda.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem agenda.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
