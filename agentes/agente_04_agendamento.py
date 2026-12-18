#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 04 — Agendamento e Encaixes Aprovados (Projeto Clínicas, B2A).

Missão (desenho do segmento, agente nº 2 do mapa): agenda organizada,
sem furo — transforma as propostas de encaixe do Agente 02 APROVADAS por
humano no plano de agenda do dia seguinte: cada encaixe aprovado vira um
registro de reserva de horário (rascunho), pronto para a equipe chamar o
paciente e confirmar. Sem aprovação registrada, não há encaixe.

Entradas:
  - agentes/saidas/relatorio_encaixes.md — saída do Agente 02 (propostas
    slot -> espera/paciente e slots sem candidato)
  - dados/aprovacao_encaixes.csv — decisão humana sobre CADA proposta:
    slot, decisao (APROVADO ou RECUSADO), observacao
  - dados/agenda.csv — confere slot, hora e profissional

REGRAS (aprovação humana é a fronteira):
  1) SEM o arquivo de aprovação, o agente PARA: proposta não aprovada
     não vira reserva.
  2) Toda proposta precisa de decisão; slot desconhecido ou duplicado
     no arquivo -> PARA.
  3) APROVADO: o slot entra no plano como "reservado para encaixe" com o
     paciente da espera — é um RASCUNHO de agenda: a reserva só vale
     depois que a equipe chamar o paciente e ele confirmar.
  4) RECUSADO: o slot volta a ficar livre no plano, com a observação da
     equipe registrada.
  5) Slots sem candidato (Agente 02) aparecem como "sem encaixe" — a
     equipe decide o que fazer com eles.

O agente NÃO faz: não contata paciente, não confirma presença, não
remarca a consulta original do slot de risco (isso é a equipe, falando
com o paciente), não altera a agenda oficial — entrega o plano.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
relatório do Agente 02 em formato inesperado, aprovação incompleta ->
PARA, nomeia arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_agenda.md
Uso: python3 agentes/agente_04_agendamento.py [--dados PASTA]
     [--encaixes ARQUIVO] [--aprovacao ARQUIVO] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path

COLUNAS_AGENDA = ["consulta_id", "data", "hora", "profissional_id",
                  "paciente_id", "procedimento", "convenio_id", "confirmacao"]
COLUNAS_APROVACAO = ["slot", "decisao", "observacao"]
DECISOES = ("APROVADO", "RECUSADO")


class FalhaDeEntrada(Exception):
    """Erro de entrada: o agente para e reporta, sem relatório parcial."""


def ler_csv(caminho: Path, colunas_obrigatorias: list, rotulo: str) -> list:
    if not caminho.exists():
        raise FalhaDeEntrada(f"arquivo de {rotulo} não encontrado: {caminho}")
    with caminho.open(newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f)
        if leitor.fieldnames is None:
            raise FalhaDeEntrada(f"arquivo de {rotulo} vazio ou ilegível: {caminho}")
        faltando = [c for c in colunas_obrigatorias if c not in leitor.fieldnames]
        if faltando:
            raise FalhaDeEntrada(
                f"arquivo de {rotulo} ({caminho.name}): coluna(s) obrigatória(s) "
                f"ausente(s) ou renomeada(s): {', '.join(faltando)}")
        return list(leitor)


def ler_encaixes(caminho: Path):
    if not caminho.exists():
        raise FalhaDeEntrada(
            f"relatório do Agente 02 não encontrado: {caminho} "
            f"(rode o Agente 02 antes)")
    texto = caminho.read_text(encoding="utf-8")
    m = re.search(r"Data de referência: (\d{2})/(\d{2})/(\d{4}) · Agenda: "
                  r"(\d{2})/(\d{2})/(\d{4})", texto)
    if not m:
        raise FalhaDeEntrada("relatorio_encaixes.md: cabeçalho em formato inesperado")
    referencia = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    dia_alvo = date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
    propostas, sem_candidato = {}, []
    secao = None
    for linha in texto.splitlines():
        if linha.startswith("## Propostas de encaixe"):
            secao = "propostas"
            continue
        if linha.startswith("## Slots sem candidato"):
            secao = "sem"
            continue
        if linha.startswith("## "):
            secao = None
            continue
        if not linha.startswith("|") or "---" in linha:
            continue
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if secao == "propostas" and len(c) == 7 and c[0] != "Slot":
            propostas[c[0]] = {"slot": c[0], "hora": c[1],
                               "profissional": c[2], "motivo": c[3],
                               "espera_id": c[4], "paciente": c[5]}
        elif secao == "sem" and len(c) == 4 and c[0] != "Slot":
            sem_candidato.append(c[0])
    if not propostas:
        raise FalhaDeEntrada("relatorio_encaixes.md: nenhuma proposta encontrada")
    return referencia, dia_alvo, propostas, sem_candidato


def ler_aprovacao(caminho: Path, propostas):
    linhas = ler_csv(caminho, COLUNAS_APROVACAO, "aprovação de encaixes")
    decisoes = {}
    for l in linhas:
        slot = (l["slot"] or "").strip()
        if not slot:
            raise FalhaDeEntrada("arquivo aprovacao_encaixes.csv: linha sem slot")
        if slot in decisoes:
            raise FalhaDeEntrada(
                f"arquivo aprovacao_encaixes.csv: slot duplicado: {slot}")
        if slot not in propostas:
            raise FalhaDeEntrada(
                f"arquivo aprovacao_encaixes.csv: slot fora das propostas do "
                f"Agente 02: {slot}")
        decisao = (l["decisao"] or "").strip().upper()
        if decisao not in DECISOES:
            raise FalhaDeEntrada(
                f"arquivo aprovacao_encaixes.csv: decisão inválida para o "
                f"slot {slot}: {l['decisao']!r} (esperado APROVADO ou RECUSADO)")
        decisoes[slot] = {"decisao": decisao,
                          "observacao": (l["observacao"] or "").strip()}
    faltando = [s for s in propostas if s not in decisoes]
    if faltando:
        raise FalhaDeEntrada(
            "arquivo aprovacao_encaixes.csv: proposta(s) sem decisão: "
            + ", ".join(sorted(faltando)))
    return decisoes


def gerar_relatorio(referencia, dia_alvo, plano, recusados, sem_candidato):
    linhas = [
        "# Plano de Agenda — Encaixes a partir da Aprovação",
        "",
        "**Clínica Vida Plena (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Agenda: "
        f"{dia_alvo.strftime('%d/%m/%Y')} · Encaixes aprovados: {len(plano)} "
        f"· Recusados: {len(recusados)} · Agente 04 — Agendamento",
        "",
        f"> {len(plano)} encaixes aprovados viraram reserva de horário "
        f"(rascunho). A reserva só vira consulta quando a equipe chamar o "
        f"paciente e ele confirmar — nenhum contato é feito pelo agente.",
        "",
        "## Reservas de encaixe (rascunho de agenda)",
        "",
        "| Slot | Hora | Profissional | Motivo | Espera | Paciente | Situação |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in sorted(plano, key=lambda x: (x["hora"], x["slot"])):
        linhas.append(
            f"| {p['slot']} | {p['hora']} | {p['profissional']} | {p['motivo']} "
            f"| {p['espera_id']} | {p['paciente']} | reservado — aguardando "
            f"confirmação da equipe com o paciente |")
    if recusados:
        linhas += ["", "## Propostas recusadas pela equipe", "",
                   "| Slot | Hora | Paciente da espera | Observação |",
                   "|---|---|---|---|"]
        for r in sorted(recusados, key=lambda x: x["hora"]):
            linhas.append(f"| {r['slot']} | {r['hora']} | {r['paciente']} | "
                          f"{r['observacao'] or '—'} |")
    if sem_candidato:
        linhas += ["", "## Slots que seguem sem encaixe", "",
                   "Do Agente 02: " + ", ".join(sem_candidato) +
                   " — a equipe decide (manter o paciente original, tentar "
                   "novo contato ou deixar o horário livre)."]
    linhas += ["", "---",
               "Relatório gerado pelo Agente 04 a partir do relatório do "
               "Agente 02 e de aprovacao_encaixes.csv (decisão humana "
               "registrada). É um plano/rascunho: a agenda oficial só muda "
               "pela equipe, após a confirmação do paciente."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 04 — Agendamento (Clínicas)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--encaixes",
                        default=str(base / "agentes" / "saidas" / "relatorio_encaixes.md"))
    parser.add_argument("--aprovacao", default=None)
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_agenda.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    aprovacao_path = (Path(args.aprovacao) if args.aprovacao
                      else dados / "aprovacao_encaixes.csv")
    try:
        referencia, dia_alvo, propostas, sem_candidato = ler_encaixes(Path(args.encaixes))
        agenda = {l["consulta_id"]: l for l in
                  ler_csv(dados / "agenda.csv", COLUNAS_AGENDA, "agenda")}
        for slot, p in propostas.items():
            if slot not in agenda:
                raise FalhaDeEntrada(
                    f"slot {slot} das propostas não está em agenda.csv")
            if agenda[slot]["hora"] != p["hora"]:
                raise FalhaDeEntrada(
                    f"slot {slot}: hora do relatório ({p['hora']}) difere da "
                    f"agenda ({agenda[slot]['hora']}) — relatório velho?")
        decisoes = ler_aprovacao(aprovacao_path, propostas)
    except FalhaDeEntrada as e:
        print(f"AGENTE 04 PAROU — {e}", file=sys.stderr)
        return 2

    plano, recusados = [], []
    for slot, p in propostas.items():
        d = decisoes[slot]
        if d["decisao"] == "APROVADO":
            plano.append(p)
        else:
            recusados.append({**p, "observacao": d["observacao"]})
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, dia_alvo, plano, recusados,
                                     sem_candidato), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Encaixes aprovados: {len(plano)} | recusados: {len(recusados)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
