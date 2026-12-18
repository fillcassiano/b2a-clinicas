#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 02 — Encaixes (Clínicas).

NÃO importa o código do agente. Recalcula o casamento a partir do
relatório do Agente 01 + lista_espera.csv (regras documentadas: vagos
primeiro, depois risco ALTO; mesmo profissional; disponibilidade
compatível com o período; ordem de solicitação) e confere
relatorio_encaixes.md, inclusive contra o gabarito. Repetibilidade e
falha limpa sem lista_espera.csv.

Uso: python3 validacao/validar_agente_02.py [--dados PASTA]
"""

import argparse
import csv
import json
import re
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


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    saidas = base / "agentes" / "saidas"
    rel = saidas / "relatorio_encaixes.md"
    if not rel.exists():
        print("relatorio_encaixes.md não existe — rode o Agente 02 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    agenda = {l["consulta_id"]: l for l in ler_csv(dados / "agenda.csv")}

    conf = (saidas / "relatorio_confirmacao.md").read_text(encoding="utf-8")
    alto, vagos = [], []
    secao_atual = None
    for linha in conf.splitlines():
        if linha.startswith("## Consultas do dia"):
            secao_atual = "c"
            continue
        if linha.startswith("## Horários vagos"):
            secao_atual = "v"
            continue
        if linha.startswith("## "):
            secao_atual = None
            continue
        if not linha.startswith("|") or "---" in linha:
            continue
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if c[0] == "Consulta":
            continue
        if secao_atual == "c" and len(c) == 8 and c[7] == "ALTO":
            alto.append(c[0])
        elif secao_atual == "v" and len(c) == 4:
            vagos.append(c[0])

    espera = sorted(ler_csv(dados / "lista_espera.csv"),
                    key=lambda e: (e["data_solicitacao"], e["espera_id"]))
    slots = [(c, "horário vago") for c in vagos] + [(c, "risco") for c in alto]
    slots.sort(key=lambda s: (0 if s[1] == "horário vago" else 1,
                              agenda[s[0]]["hora"], s[0]))
    usados, esperado, sem = set(), {}, []
    for cid, _motivo in slots:
        a = agenda[cid]
        per = "manha" if int(a["hora"].split(":")[0]) < 12 else "tarde"
        cand = None
        for e in espera:
            if e["espera_id"] in usados:
                continue
            if e["profissional_id"] != a["profissional_id"]:
                continue
            if e["disponibilidade"] not in (per, "qualquer"):
                continue
            cand = e
            break
        if cand is None:
            sem.append(cid)
        else:
            usados.add(cand["espera_id"])
            esperado[cid] = cand["espera_id"]

    prop = {c[0]: c[4] for c in linhas(secao(texto, "## Propostas de encaixe"))
            if c[0] != "Slot"}
    ok(prop == esperado, f"propostas == recálculo do casamento ({prop})")
    ok(prop == gab["encaixes_esperados"], "propostas == gabarito")
    sem_rel = [c[0] for c in linhas(secao(texto, "## Slots sem candidato"))
               if c[0] != "Slot"]
    ok(sem_rel == sem == gab["sem_candidato"],
       f"sem candidato == gabarito ({sem_rel})")
    m = re.search(r"Quem continua na lista de espera\s*\n\n(.+)\.", texto)
    restantes = set(re.findall(r"(E\d+)", m.group(1))) if m else set()
    ok(restantes == {e["espera_id"] for e in espera} - usados,
       f"quem fica na lista == recálculo ({sorted(restantes)})")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_02_encaixes.py"
        r1, r2 = tmp / "e1.md", tmp / "e2.md"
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
            if f.name != "lista_espera.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "lista_espera.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem lista_espera.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
