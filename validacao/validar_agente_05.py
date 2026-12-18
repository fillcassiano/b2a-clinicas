#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 05 — Recepção Digital (Clínicas).

NÃO importa o código do agente. Confere relatorio_atendimento.md contra
consultas_pacientes.csv, informacoes.csv, convenios.csv e o gabarito:
  1. Desfecho por tipo: info/convenio -> RESPONDIDA; clinico/reclamacao/
     outro -> ENCAMINHADA; e == gabarito.
  2. Conteúdo: respostas de informação trazem o texto oficial; convênio
     responde aceito/não aceito conforme a base.
  3. FRONTEIRA CLÍNICA: nenhuma resposta de consulta tipo clinico contém
     conteúdo — todas são encaminhamento.
  4. Totais do cabeçalho; repetibilidade; falha limpa.

Uso: python3 validacao/validar_agente_05.py [--dados PASTA]
"""

import argparse
import csv
import json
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


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_atendimento.md"
    if not rel.exists():
        print("relatorio_atendimento.md não existe — rode o Agente 05 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    consultas = ler_csv(dados / "consultas_pacientes.csv")
    infos = {l["info_id"]: l for l in ler_csv(dados / "informacoes.csv")}
    convenios = {l["convenio_id"]: l for l in ler_csv(dados / "convenios.csv")}

    linhas = {}
    for l in texto.splitlines():
        if l.startswith("| C"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if c[0] != "Consulta":
                linhas[c[0]] = c
    ok(len(linhas) == len(consultas),
       f"relatório tem {len(linhas)} linhas == {len(consultas)} consultas")

    esperado_tipo = {"endereco": "RESPONDIDA", "horarios": "RESPONDIDA",
                     "preparo": "RESPONDIDA", "documentos": "RESPONDIDA",
                     "convenio": "RESPONDIDA", "clinico": "ENCAMINHADA",
                     "reclamacao": "ENCAMINHADA", "outro": "ENCAMINHADA"}
    for con in sorted(consultas, key=lambda x: x["consulta_id"]):
        cid = con["consulta_id"]
        if cid not in linhas:
            ok(False, f"{cid}: linha presente")
            continue
        c = linhas[cid]
        ok(c[4] == esperado_tipo[con["tipo"]] == gab["consultas_desfecho"][cid],
           f"{cid} ({con['tipo']}): desfecho {c[4]} == esperado")
        resposta = c[5]
        if con["tipo"] in ("endereco", "horarios", "preparo", "documentos"):
            ok(infos[con["referencia"]]["texto"] in resposta,
               f"{cid}: resposta traz o texto oficial cadastrado")
        elif con["tipo"] == "convenio":
            cv = convenios[con["referencia"]]
            ok(cv["nome"] in resposta
               and (cv["aceito"] == "sim") == ("aceitamos" in resposta.lower()),
               f"{cid}: convênio {cv['nome']} aceito={cv['aceito']} conforme a base")
        elif con["tipo"] == "clinico":
            ok("Encaminhada" in resposta and "não trata" in resposta,
               f"{cid}: assunto clínico encaminhado, sem conteúdo clínico")

    n_resp = sum(1 for c in linhas.values() if c[4] == "RESPONDIDA")
    n_enc = sum(1 for c in linhas.values() if c[4] == "ENCAMINHADA")
    ok(f"Respondidas pelo agente: {n_resp}" in texto
       and f"Encaminhadas para humano: {n_enc}" in texto,
       f"cabeçalho confere ({n_resp} respondidas, {n_enc} encaminhadas)")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_05_atendimento.py"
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
            if f.name != "consultas_pacientes.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "consultas_pacientes.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem consultas_pacientes.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
