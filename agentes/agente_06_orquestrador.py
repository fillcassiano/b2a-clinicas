#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 06 — Gerente Orquestrador (Projeto Clínicas de Saúde, B2A).

Missão (desenho do segmento, agente nº 1 do mapa): o relatório vivo da
gestão — confere os relatórios da cadeia do dia e entrega UM resumo
consolidado: agenda de amanhã e risco de falta, encaixes propostos e
aprovados, autorizações pedindo ação e o atendimento digital. Se
qualquer elo falhar ou um número não fechar, para e nomeia o elo —
nunca monta um resumo parcial como se fosse o dia completo.

Cadeia: Agente 01 (Confirmação) -> 02 (Encaixes) -> 03 (Autorizações)
-> 04 (Agendamento) -> 05 (Recepção Digital). O orquestrador NÃO roda
os agentes: lê os relatórios já gerados em agentes/saidas/ e confere
número a número, incluindo os fechamentos entre elos:
  - propostas + slots sem candidato (Ag. 02) == vagos + risco ALTO (Ag. 01)
  - aprovados + recusados (Ag. 04) == propostas (Ag. 02)
  - respondidas + encaminhadas (Ag. 05) == consultas (Ag. 05)

O resumo é administrativo: nenhum dado clínico entra ou sai daqui.

Exceções (falha limpa): relatório faltando, número ilegível, soma que
não fecha -> PARA, nomeia o relatório e a conferência, sem resumo
parcial, código 2.

Saída: agentes/saidas/relatorio_do_dia.md
Uso: python3 agentes/agente_06_orquestrador.py [--saidas PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import re
import sys
from pathlib import Path


class FalhaDeEntrada(Exception):
    """Erro de entrada: o agente para e reporta, sem relatório parcial."""


def ler_relatorio(saidas: Path, nome: str, agente: str) -> str:
    caminho = saidas / nome
    if not caminho.exists():
        raise FalhaDeEntrada(
            f"relatório não encontrado: {nome} ({agente}). A cadeia do dia "
            f"está incompleta — rode o agente correspondente antes.")
    return caminho.read_text(encoding="utf-8")


def extrair(texto, padrao, rotulo, arquivo):
    m = re.search(padrao, texto)
    if not m:
        raise FalhaDeEntrada(
            f"{arquivo}: número '{rotulo}' não encontrado em formato esperado")
    return m


def gerar_resumo(referencia, dia_alvo, r):
    linhas = [
        "# Resumo do Dia — Gerente Orquestrador",
        "",
        "**Clínica Vida Plena (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {referencia} · Agenda de {dia_alvo} · Agente 06 "
        f"— Gerente Orquestrador",
        "",
        f"> Dia consolidado: agenda de amanhã com {r['consultas']} consultas "
        f"e {r['vagos']} horários vagos; {r['alto']} em risco ALTO de falta; "
        f"{r['aprovados']} encaixes aprovados aguardando a confirmação da "
        f"equipe com os pacientes; {r['vencendo']} autorização(ões) "
        f"vencendo e {r['negadas']} negada(s) para a equipe; "
        f"{r['encaminhadas']} atendimentos nas mãos da equipe.",
        "",
        "## Números do dia",
        "",
        f"- Agenda de amanhã: {r['consultas']} consultas · {r['vagos']} horários vagos",
        f"- Risco de falta: ALTO {r['alto']} · MÉDIO {r['medio']} · BAIXO {r['baixo']}",
        f"- Lista de espera: {r['propostas']} encaixes propostos · {r['sem_candidato']} slots sem candidato",
        f"- Encaixes aprovados (rascunho de agenda): {r['aprovados']} · recusados: {r['recusados']}",
        f"- Autorizações: {r['autorizacoes']} acompanhadas · {r['vencendo']} vencendo · {r['aguardando']} aguardando documento · {r['negadas']} negadas",
        f"- Recepção digital: {r['at_consultas']} consultas · {r['respondidas']} respondidas · {r['encaminhadas']} encaminhadas",
        "",
        "## Conferências entre os relatórios",
        "",
        "- Propostas + sem candidato (Ag. 02) == vagos + risco ALTO (Ag. 01) ✔",
        "- Aprovados + recusados (Ag. 04) == propostas (Ag. 02) ✔",
        "- Respondidas + encaminhadas (Ag. 05) == consultas (Ag. 05) ✔",
        "",
        "---",
        "Resumo gerado pelo Agente 06 somente a partir dos relatórios dos "
        "Agentes 01–05, com conferência cruzada. Nenhum fato novo é criado "
        "aqui; decisões continuam humanas e o atendimento clínico continua "
        "exclusivo dos profissionais de saúde.",
    ]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 06 — Gerente Orquestrador (Clínicas)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--saidas", default=str(base / "agentes" / "saidas"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_do_dia.md"))
    args = parser.parse_args()
    saidas = Path(args.saidas)
    try:
        conf = ler_relatorio(saidas, "relatorio_confirmacao.md", "Agente 01 — Confirmação")
        enc = ler_relatorio(saidas, "relatorio_encaixes.md", "Agente 02 — Encaixes")
        aut = ler_relatorio(saidas, "relatorio_autorizacoes.md", "Agente 03 — Autorizações")
        agd = ler_relatorio(saidas, "relatorio_agenda.md", "Agente 04 — Agendamento")
        ate = ler_relatorio(saidas, "relatorio_atendimento.md", "Agente 05 — Recepção Digital")

        m = extrair(conf, r"Data de referência: (\d{2}/\d{2}/\d{4}) · Agenda "
                    r"analisada: (\d{2}/\d{2}/\d{4})", "referência",
                    "relatorio_confirmacao.md")
        referencia, dia_alvo = m.group(1), m.group(2)
        consultas = int(extrair(conf, r"Consultas: (\d+)", "consultas",
                                "relatorio_confirmacao.md").group(1))
        vagos = int(extrair(conf, r"Horários vagos: (\d+)", "vagos",
                            "relatorio_confirmacao.md").group(1))
        alto = sum(1 for l in conf.splitlines()
                   if l.startswith("|") and l.rstrip().endswith("| ALTO |"))
        medio = sum(1 for l in conf.splitlines()
                    if l.startswith("|") and l.rstrip().endswith("| MÉDIO |"))
        baixo = sum(1 for l in conf.splitlines()
                    if l.startswith("|") and l.rstrip().endswith("| BAIXO |"))
        if alto + medio + baixo != consultas:
            raise FalhaDeEntrada(
                f"relatorio_confirmacao.md: riscos somam {alto + medio + baixo}, "
                f"mas o cabeçalho diz {consultas} consultas")
        propostas = int(extrair(enc, r"Propostas: (\d+)", "propostas",
                                "relatorio_encaixes.md").group(1))
        sem_candidato = int(extrair(enc, r"Slots sem candidato: (\d+)",
                                    "sem candidato", "relatorio_encaixes.md").group(1))
        if propostas + sem_candidato != vagos + alto:
            raise FalhaDeEntrada(
                f"relatorio_encaixes.md: propostas ({propostas}) + sem "
                f"candidato ({sem_candidato}) != vagos ({vagos}) + risco "
                f"ALTO ({alto}) do Agente 01")
        autorizacoes = int(extrair(aut, r"Solicitações: (\d+)", "solicitações",
                                   "relatorio_autorizacoes.md").group(1))
        vencendo = int(extrair(aut, r"Vencendo: (\d+)", "vencendo",
                               "relatorio_autorizacoes.md").group(1))
        aguardando = int(extrair(aut, r"Aguardando documento: (\d+)",
                                 "aguardando documento",
                                 "relatorio_autorizacoes.md").group(1))
        negadas = int(extrair(aut, r"Negadas: (\d+)", "negadas",
                              "relatorio_autorizacoes.md").group(1))
        aprovados = int(extrair(agd, r"Encaixes aprovados: (\d+)", "aprovados",
                                "relatorio_agenda.md").group(1))
        recusados = int(extrair(agd, r"Recusados: (\d+)", "recusados",
                                "relatorio_agenda.md").group(1))
        if aprovados + recusados != propostas:
            raise FalhaDeEntrada(
                f"relatorio_agenda.md: aprovados ({aprovados}) + recusados "
                f"({recusados}) != propostas ({propostas}) do Agente 02")
        at_consultas = int(extrair(ate, r"Consultas simuladas: (\d+)",
                                   "consultas", "relatorio_atendimento.md").group(1))
        respondidas = int(extrair(ate, r"Respondidas pelo agente: (\d+)",
                                  "respondidas", "relatorio_atendimento.md").group(1))
        encaminhadas = int(extrair(ate, r"Encaminhadas para humano: (\d+)",
                                   "encaminhadas", "relatorio_atendimento.md").group(1))
        if respondidas + encaminhadas != at_consultas:
            raise FalhaDeEntrada(
                f"relatorio_atendimento.md: respondidas ({respondidas}) + "
                f"encaminhadas ({encaminhadas}) != consultas ({at_consultas})")
    except FalhaDeEntrada as e:
        print(f"AGENTE 06 PAROU — {e}", file=sys.stderr)
        return 2

    r = {"consultas": consultas, "vagos": vagos, "alto": alto, "medio": medio,
         "baixo": baixo, "propostas": propostas, "sem_candidato": sem_candidato,
         "autorizacoes": autorizacoes, "vencendo": vencendo,
         "aguardando": aguardando, "negadas": negadas,
         "aprovados": aprovados, "recusados": recusados,
         "at_consultas": at_consultas, "respondidas": respondidas,
         "encaminhadas": encaminhadas}
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_resumo(referencia, dia_alvo, r), encoding="utf-8")
    print(f"Resumo do dia gerado: {saida}")
    print(f"Resumo: {consultas} consultas | {alto} risco alto | {aprovados} "
          f"encaixes aprovados | {at_consultas} atendimentos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
