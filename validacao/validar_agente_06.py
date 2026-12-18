#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 06 — Gerente Orquestrador (Clínicas).

NÃO importa o código do agente. Extrai os números dos 5 relatórios-fonte
de forma independente e confere o relatorio_do_dia.md, incluindo os
fechamentos entre elos. Falha limpa com a pasta de saídas vazia.

Uso: python3 validacao/validar_agente_06.py
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def num(texto, padrao):
    m = re.search(padrao, texto)
    return int(m.group(1)) if m else None


def main():
    base = Path(__file__).resolve().parent.parent
    saidas = base / "agentes" / "saidas"
    rel = saidas / "relatorio_do_dia.md"
    if not rel.exists():
        print("relatorio_do_dia.md não existe — rode o Agente 06 antes.")
        return 1
    resumo = rel.read_text(encoding="utf-8")
    conf = (saidas / "relatorio_confirmacao.md").read_text(encoding="utf-8")
    enc = (saidas / "relatorio_encaixes.md").read_text(encoding="utf-8")
    aut = (saidas / "relatorio_autorizacoes.md").read_text(encoding="utf-8")
    agd = (saidas / "relatorio_agenda.md").read_text(encoding="utf-8")
    ate = (saidas / "relatorio_atendimento.md").read_text(encoding="utf-8")

    pares = [
        ("consultas", num(conf, r"Consultas: (\d+)"),
         num(resumo, r"agenda de amanhã com (\d+) consultas")),
        ("vagos", num(conf, r"Horários vagos: (\d+)"),
         num(resumo, r"e (\d+) horários vagos")),
        ("risco ALTO", num(conf, r"(\d+) consultas em risco ALTO"),
         num(resumo, r"Risco de falta: ALTO (\d+)")),
        ("propostas", num(enc, r"Propostas: (\d+)"),
         num(resumo, r"Lista de espera: (\d+) encaixes propostos")),
        ("sem candidato", num(enc, r"Slots sem candidato: (\d+)"),
         num(resumo, r"· (\d+) slots sem candidato")),
        ("aprovados", num(agd, r"Encaixes aprovados: (\d+)"),
         num(resumo, r"Encaixes aprovados \(rascunho de agenda\): (\d+)")),
        ("autorizações", num(aut, r"Solicitações: (\d+)"),
         num(resumo, r"Autorizações: (\d+) acompanhadas")),
        ("vencendo", num(aut, r"Vencendo: (\d+)"),
         num(resumo, r"· (\d+) vencendo ·")),
        ("negadas", num(aut, r"Negadas: (\d+)"),
         num(resumo, r"· (\d+) negadas")),
        ("atendimentos", num(ate, r"Consultas simuladas: (\d+)"),
         num(resumo, r"Recepção digital: (\d+) consultas")),
        ("encaminhadas", num(ate, r"Encaminhadas para humano: (\d+)"),
         num(resumo, r"· (\d+) encaminhadas")),
    ]
    for rotulo, fonte, no_resumo in pares:
        ok(fonte is not None and fonte == no_resumo,
           f"{rotulo}: fonte {fonte} == resumo {no_resumo}")

    alto = num(conf, r"(\d+) consultas em risco ALTO")
    ok(num(enc, r"Propostas: (\d+)") + num(enc, r"Slots sem candidato: (\d+)")
       == num(conf, r"Horários vagos: (\d+)") + alto,
       "fechamento Ag.01 x Ag.02 confere")
    ok(num(agd, r"Encaixes aprovados: (\d+)") + num(agd, r"Recusados: (\d+)")
       == num(enc, r"Propostas: (\d+)"),
       "fechamento Ag.02 x Ag.04 confere")
    ok("Nenhum fato novo" in resumo, "fronteira declarada (consolida sem fato novo)")

    with tempfile.TemporaryDirectory() as tmp:
        vazia = Path(tmp) / "saidas"
        vazia.mkdir()
        agente = base / "agentes" / "agente_06_orquestrador.py"
        res = subprocess.run([sys.executable, str(agente), "--saidas", str(vazia),
                              "--saida", str(Path(tmp) / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "relatorio_confirmacao.md" in res.stderr
           and not (Path(tmp) / "x.md").exists(),
           "falha limpa: pasta vazia -> exit 2 nomeando o relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
