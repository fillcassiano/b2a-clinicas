#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 01 — Confirmação e Risco de Falta (Projeto Clínicas de Saúde, B2A).

Missão (desenho do segmento, agente nº 3 do mapa): combater a falta
(no-show) com confirmação ativa — na véspera, lê a agenda do dia seguinte
e classifica CADA consulta pelo risco de falta, a partir do status de
confirmação e do histórico de faltas do paciente, para a equipe agir:
confirmar de novo, reagendar ou liberar o horário para a lista de espera
(Agente 02). É o detector do problema central da clínica: a agenda furada.

Entradas (CSV, pasta dados/ por padrão):
  - agenda.csv        consulta_id, data, hora, profissional_id,
                      paciente_id, procedimento, convenio_id, confirmacao
                      (confirmada | pendente | sem_resposta | vago)
  - pacientes.csv     paciente_id, nome, faltas_anteriores,
                      consultas_anteriores (histórico administrativo)
  - profissionais.csv profissional_id, nome, especialidade

REGRAS DE RISCO (documentadas; só dados administrativos):
  - Dia-alvo = maior data da agenda; referência = dia-alvo − 1.
  - Horário "vago" (sem paciente) é listado à parte: é perda certa se
    ninguém encaixar.
  - ALTO: sem_resposta E faltas_anteriores >= 2.
  - MÉDIO: pendente, OU sem_resposta com faltas_anteriores == 1.
  - BAIXO: confirmada, OU sem_resposta com 0 faltas.
  - O risco é uma estimativa operacional para priorizar a ação da
    equipe — não é juízo sobre o paciente e não muda nada sozinho:
    quem reagenda, libera horário ou decide é a equipe humana.

O agente NÃO faz: não entra em contato com paciente, não remarca nem
cancela, não libera horário (isso é decisão humana a partir deste
relatório e do Agente 02), e NÃO toca em nada clínico — trabalha só com
agenda, confirmação e histórico de faltas.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
valor inválido, status de confirmação desconhecido, paciente ou
profissional fora do cadastro -> PARA, nomeia arquivo/campo, sem
relatório parcial, código 2.

Saída: agentes/saidas/relatorio_confirmacao.md
Uso: python3 agentes/agente_01_confirmacao.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

COLUNAS_AGENDA = ["consulta_id", "data", "hora", "profissional_id",
                  "paciente_id", "procedimento", "convenio_id", "confirmacao"]
COLUNAS_PACIENTES = ["paciente_id", "nome", "faltas_anteriores",
                     "consultas_anteriores"]
COLUNAS_PROFISSIONAIS = ["profissional_id", "nome", "especialidade"]
CONFIRMACOES = ("confirmada", "pendente", "sem_resposta", "vago")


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


def inteiro(valor, arquivo, campo, chave):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def risco_de(confirmacao, faltas):
    if confirmacao == "sem_resposta" and faltas >= 2:
        return "ALTO"
    if confirmacao == "pendente" or (confirmacao == "sem_resposta" and faltas == 1):
        return "MÉDIO"
    return "BAIXO"


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def gerar_relatorio(referencia, dia_alvo, consultas, vagos, profissionais):
    cont = {"ALTO": 0, "MÉDIO": 0, "BAIXO": 0}
    for c in consultas:
        cont[c["risco"]] += 1
    linhas = [
        "# Relatório de Confirmação e Risco de Falta",
        "",
        "**Clínica Vida Plena (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Agenda analisada: "
        f"{fmt_data(dia_alvo)} · Consultas: {len(consultas)} · Horários "
        f"vagos: {len(vagos)} · Agente 01 — Confirmação e Risco de Falta",
        "",
        f"> {cont['ALTO']} consultas em risco ALTO de falta, {cont['MÉDIO']} "
        f"em risco MÉDIO e {len(vagos)} horários vagos. Risco alto e horário "
        f"vago são os candidatos a encaixe da lista de espera (Agente 02).",
        "",
        "## Consultas do dia, por risco",
        "",
        "| Consulta | Hora | Profissional | Paciente | Procedimento | Confirmação | Faltas anteriores | Risco |",
        "|---|---|---|---|---|---|---|---|",
    ]
    ordem = {"ALTO": 0, "MÉDIO": 1, "BAIXO": 2}
    for c in sorted(consultas, key=lambda x: (ordem[x["risco"]], x["hora"], x["consulta_id"])):
        prof = profissionais[c["profissional_id"]]
        linhas.append(
            f"| {c['consulta_id']} | {c['hora']} | {prof['nome']} | "
            f"{c['paciente_nome']} | {c['procedimento']} | {c['confirmacao']} "
            f"| {c['faltas']} | {c['risco']} |")
    linhas += ["", "## Horários vagos", "",
               "| Consulta | Hora | Profissional | Procedimento |",
               "|---|---|---|---|"]
    for v in sorted(vagos, key=lambda x: x["hora"]):
        prof = profissionais[v["profissional_id"]]
        linhas.append(f"| {v['consulta_id']} | {v['hora']} | {prof['nome']} "
                      f"| {v['procedimento']} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 01 a partir de agenda.csv e do "
               "histórico administrativo de faltas (pacientes.csv). O risco "
               "prioriza a ação da equipe; reagendar, liberar horário e "
               "contatar paciente são ações humanas. Nenhum dado clínico é "
               "usado ou gerado aqui."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 01 — Confirmação e Risco de Falta (Clínicas)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_confirmacao.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        pacientes = {}
        for l in ler_csv(dados / "pacientes.csv", COLUNAS_PACIENTES, "pacientes"):
            pid = (l["paciente_id"] or "").strip()
            if not pid:
                raise FalhaDeEntrada("arquivo pacientes.csv: linha sem paciente_id")
            pacientes[pid] = {
                "nome": l["nome"],
                "faltas": inteiro(l["faltas_anteriores"], "pacientes.csv",
                                  "faltas_anteriores", pid)}
        profissionais = {}
        for l in ler_csv(dados / "profissionais.csv", COLUNAS_PROFISSIONAIS,
                         "profissionais"):
            prid = (l["profissional_id"] or "").strip()
            if not prid:
                raise FalhaDeEntrada("arquivo profissionais.csv: linha sem profissional_id")
            profissionais[prid] = {"nome": l["nome"],
                                   "especialidade": l["especialidade"]}
        agenda_raw = ler_csv(dados / "agenda.csv", COLUNAS_AGENDA, "agenda")
        if not agenda_raw:
            raise FalhaDeEntrada("arquivo agenda.csv: nenhuma linha de agenda")
        try:
            datas = [date.fromisoformat((l["data"] or "").strip()) for l in agenda_raw]
        except ValueError:
            raise FalhaDeEntrada("arquivo agenda.csv: campo 'data' com valor inválido")
    except FalhaDeEntrada as e:
        print(f"AGENTE 01 PAROU — {e}", file=sys.stderr)
        return 2

    dia_alvo = max(datas)
    referencia = dia_alvo - timedelta(days=1)
    consultas, vagos = [], []
    for l, d in zip(agenda_raw, datas):
        if d != dia_alvo:
            continue
        cid = (l["consulta_id"] or "").strip()
        confirmacao = (l["confirmacao"] or "").strip()
        if confirmacao not in CONFIRMACOES:
            print(f"AGENTE 01 PAROU — arquivo agenda.csv: status de confirmação "
                  f"desconhecido na consulta {cid}: {l['confirmacao']!r}",
                  file=sys.stderr)
            return 2
        prid = (l["profissional_id"] or "").strip()
        if prid not in profissionais:
            print(f"AGENTE 01 PAROU — arquivo agenda.csv: profissional fora do "
                  f"cadastro na consulta {cid}: {prid}", file=sys.stderr)
            return 2
        pid = (l["paciente_id"] or "").strip()
        registro = {"consulta_id": cid, "hora": (l["hora"] or "").strip(),
                    "profissional_id": prid,
                    "procedimento": l["procedimento"]}
        if confirmacao == "vago" or not pid:
            vagos.append(registro)
            continue
        if pid not in pacientes:
            print(f"AGENTE 01 PAROU — arquivo agenda.csv: paciente fora do "
                  f"cadastro na consulta {cid}: {pid}", file=sys.stderr)
            return 2
        registro.update({"paciente_nome": pacientes[pid]["nome"],
                         "confirmacao": confirmacao,
                         "faltas": pacientes[pid]["faltas"],
                         "risco": risco_de(confirmacao, pacientes[pid]["faltas"])})
        consultas.append(registro)

    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, dia_alvo, consultas, vagos,
                                     profissionais), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Consultas: {len(consultas)} | vagos: {len(vagos)} | risco alto: "
          f"{sum(1 for c in consultas if c['risco'] == 'ALTO')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
