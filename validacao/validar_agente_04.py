#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 04 — Agendamento (Clínicas).

NÃO importa o código do agente. Confere relatorio_agenda.md contra o
relatório do Agente 02 e aprovacao_encaixes.csv: reservas == propostas
APROVADAS; seção de recusados == RECUSADOS; slots sem encaixe ==
Agente 02; e a fronteira central: sem o arquivo de aprovação o agente
para (exit 2, sem relatório).

Uso: python3 validacao/validar_agente_04.py [--dados PASTA]
"""

import argparse
import csv
import subprocess
import sys
import tempfile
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
    rel = saidas / "relatorio_agenda.md"
    if not rel.exists():
        print("relatorio_agenda.md não existe — rode o Agente 04 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    enc = (saidas / "relatorio_encaixes.md").read_text(encoding="utf-8")
    propostas = {c[0]: c for c in linhas(secao(enc, "## Propostas de encaixe"))
                 if c[0] != "Slot"}
    aprovacao = {l["slot"]: l for l in ler_csv(dados / "aprovacao_encaixes.csv")}
    ok(set(aprovacao) == set(propostas),
       "aprovação cobre exatamente as propostas do Agente 02")

    reservas = {c[0]: c for c in linhas(secao(texto, "## Reservas de encaixe"))
                if c[0] != "Slot"}
    aprovados = {s for s, a in aprovacao.items() if a["decisao"] == "APROVADO"}
    ok(set(reservas) == aprovados,
       f"reservas == propostas aprovadas ({sorted(reservas)})")
    for slot, c in reservas.items():
        ok(c[4] == propostas[slot][4] and c[5] == propostas[slot][5]
           and "reservado" in c[6],
           f"{slot}: espera/paciente conferem com a proposta; situação = reservado (rascunho)")
    recusados = {c[0] for c in linhas(secao(texto, "## Propostas recusadas"))
                 if c[0] != "Slot"}
    ok(recusados == {s for s, a in aprovacao.items() if a["decisao"] == "RECUSADO"},
       f"recusados == decisões RECUSADO ({sorted(recusados)})")
    sem_enc = {c[0] for c in linhas(secao(enc, "## Slots sem candidato"))
               if c[0] != "Slot"}
    ok(all(s in texto for s in sem_enc),
       "slots sem encaixe do Agente 02 aparecem no plano")
    ok("rascunho" in texto and "nenhum contato é feito pelo agente" in texto,
       "fronteira declarada (rascunho; contato é da equipe)")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        copia = tmp / "dados"
        copia.mkdir()
        for f in dados.iterdir():
            if f.name != "aprovacao_encaixes.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        agente = base / "agentes" / "agente_04_agendamento.py"
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "aprovacao_encaixes.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem aprovação -> exit 2, sem relatório (sem aprovação, sem encaixe)")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
