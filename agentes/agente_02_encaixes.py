#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 02 — Lista de Espera e Encaixes (Projeto Clínicas de Saúde, B2A).

Missão (desenho do segmento, agente nº 5 do mapa): horário vago não fica
vago — cruza os horários vagos e as consultas em risco ALTO de falta
(saída do Agente 01) com a lista de espera e PROPÕE encaixes, na ordem
da lista, para a equipe aprovar. Proposta não é agendamento: quem chama
o paciente e confirma é humano (o encaixe só vira agenda no Agente 04,
com aprovação registrada).

Entradas:
  - agentes/saidas/relatorio_confirmacao.md — saída do Agente 01
    (consultas em risco ALTO e horários vagos, com hora e profissional)
  - dados/agenda.csv — confere os slots (profissional e hora)
  - dados/lista_espera.csv — espera_id, paciente_id, profissional_id,
    procedimento, disponibilidade (manha | tarde | qualquer),
    data_solicitacao
  - dados/pacientes.csv e dados/profissionais.csv — nomes

REGRAS DE CASAMENTO (documentadas):
  1) Ordem dos slots: primeiro os VAGOS (perda certa), depois os de
     risco ALTO; dentro de cada grupo, por hora.
  2) Candidato: mesmo profissional do slot; disponibilidade compatível
     com o período do horário (antes das 12h = manha; 12h em diante =
     tarde; "qualquer" casa com os dois). Procedimento da espera não
     precisa ser igual ao do slot (a equipe confirma a adequação).
  3) Ordem da lista: data_solicitacao mais antiga primeiro (desempate:
     espera_id). Cada espera é proposta no máximo uma vez.
  4) Slot sem candidato fica marcado "sem candidato" — a equipe decide
     (manter, tentar de novo mais tarde ou deixar vago).

O agente NÃO faz: não contata paciente, não agenda, não promete horário
a ninguém. E não toca em nada clínico.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
relatório do Agente 01 em formato inesperado, espera com paciente ou
profissional fora do cadastro -> PARA, nomeia arquivo/campo, sem
relatório parcial, código 2.

Saída: agentes/saidas/relatorio_encaixes.md
Uso: python3 agentes/agente_02_encaixes.py [--dados PASTA]
     [--confirmacao ARQUIVO] [--saida ARQUIVO]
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
COLUNAS_ESPERA = ["espera_id", "paciente_id", "profissional_id",
                  "procedimento", "disponibilidade", "data_solicitacao"]
COLUNAS_PACIENTES = ["paciente_id", "nome", "faltas_anteriores",
                     "consultas_anteriores"]
COLUNAS_PROFISSIONAIS = ["profissional_id", "nome", "especialidade"]
DISPONIBILIDADES = ("manha", "tarde", "qualquer")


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


def ler_confirmacao(caminho: Path):
    if not caminho.exists():
        raise FalhaDeEntrada(
            f"relatório do Agente 01 não encontrado: {caminho} "
            f"(rode o Agente 01 antes)")
    texto = caminho.read_text(encoding="utf-8")
    m = re.search(r"Data de referência: (\d{2})/(\d{2})/(\d{4}) · Agenda "
                  r"analisada: (\d{2})/(\d{2})/(\d{4})", texto)
    if not m:
        raise FalhaDeEntrada(
            "relatorio_confirmacao.md: cabeçalho em formato inesperado")
    referencia = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    dia_alvo = date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
    alto, vagos = [], []
    secao = None
    for linha in texto.splitlines():
        if linha.startswith("## Consultas do dia"):
            secao = "consultas"
            continue
        if linha.startswith("## Horários vagos"):
            secao = "vagos"
            continue
        if linha.startswith("## "):
            secao = None
            continue
        if not linha.startswith("|") or "---" in linha:
            continue
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if c[0] in ("Consulta", "Slot"):
            continue  # cabeçalho da tabela
        if secao == "consultas" and len(c) == 8 and c[7] == "ALTO":
            alto.append(c[0])
        elif secao == "vagos" and len(c) == 4:
            vagos.append(c[0])
    return referencia, dia_alvo, vagos, alto


def periodo(hora):
    return "manha" if int(hora.split(":")[0]) < 12 else "tarde"


def gerar_relatorio(referencia, dia_alvo, propostas, sem_candidato, espera_restante):
    linhas = [
        "# Relatório de Encaixes Propostos — Lista de Espera",
        "",
        "**Clínica Vida Plena (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Agenda: "
        f"{dia_alvo.strftime('%d/%m/%Y')} · Propostas: {len(propostas)} · "
        f"Slots sem candidato: {len(sem_candidato)} · Agente 02 — Lista de "
        f"Espera e Encaixes",
        "",
        f"> {len(propostas)} encaixes propostos a partir dos horários vagos "
        f"e do risco alto do Agente 01. Proposta não é agendamento: a "
        f"equipe aprova, chama o paciente e só então o Agente 04 registra.",
        "",
        "## Propostas de encaixe (para aprovação humana)",
        "",
        "| Slot | Hora | Profissional | Motivo | Espera | Paciente | Solicitado em |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in propostas:
        linhas.append(
            f"| {p['slot']} | {p['hora']} | {p['profissional']} | {p['motivo']} "
            f"| {p['espera_id']} | {p['paciente']} | {p['solicitado']} |")
    linhas += ["", "## Slots sem candidato na lista", ""]
    if sem_candidato:
        linhas += ["| Slot | Hora | Profissional | Motivo |", "|---|---|---|---|"]
        for s in sem_candidato:
            linhas.append(f"| {s['slot']} | {s['hora']} | {s['profissional']} "
                          f"| {s['motivo']} |")
    else:
        linhas.append("Nenhum.")
    if espera_restante:
        linhas += ["", "## Quem continua na lista de espera", "",
                   ", ".join(f"{e['espera_id']} ({e['paciente']})"
                             for e in espera_restante) + "."]
    linhas += ["", "---",
               "Relatório gerado pelo Agente 02 a partir do relatório do "
               "Agente 01 e de lista_espera.csv. Casamento: mesmo "
               "profissional, disponibilidade compatível com o período, "
               "ordem de solicitação. Nenhum contato com paciente é feito "
               "pelo agente."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 02 — Lista de Espera e Encaixes (Clínicas)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--confirmacao",
                        default=str(base / "agentes" / "saidas" / "relatorio_confirmacao.md"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_encaixes.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        referencia, dia_alvo, vagos_ids, alto_ids = ler_confirmacao(Path(args.confirmacao))
        agenda = {l["consulta_id"]: l for l in
                  ler_csv(dados / "agenda.csv", COLUNAS_AGENDA, "agenda")}
        pacientes = {l["paciente_id"]: l["nome"] for l in
                     ler_csv(dados / "pacientes.csv", COLUNAS_PACIENTES, "pacientes")}
        profissionais = {l["profissional_id"]: l["nome"] for l in
                         ler_csv(dados / "profissionais.csv", COLUNAS_PROFISSIONAIS,
                                 "profissionais")}
        espera = []
        for l in ler_csv(dados / "lista_espera.csv", COLUNAS_ESPERA, "lista de espera"):
            eid = (l["espera_id"] or "").strip()
            disp = (l["disponibilidade"] or "").strip()
            if disp not in DISPONIBILIDADES:
                raise FalhaDeEntrada(
                    f"arquivo lista_espera.csv: disponibilidade inválida na "
                    f"espera {eid}: {l['disponibilidade']!r}")
            if (l["paciente_id"] or "").strip() not in pacientes:
                raise FalhaDeEntrada(
                    f"arquivo lista_espera.csv: paciente fora do cadastro na "
                    f"espera {eid}: {l['paciente_id']}")
            if (l["profissional_id"] or "").strip() not in profissionais:
                raise FalhaDeEntrada(
                    f"arquivo lista_espera.csv: profissional fora do cadastro "
                    f"na espera {eid}: {l['profissional_id']}")
            try:
                sol = date.fromisoformat((l["data_solicitacao"] or "").strip())
            except ValueError:
                raise FalhaDeEntrada(
                    f"arquivo lista_espera.csv: data_solicitacao inválida na espera {eid}")
            espera.append({"espera_id": eid, "paciente_id": l["paciente_id"],
                           "profissional_id": l["profissional_id"],
                           "disponibilidade": disp, "solicitacao": sol})
    except FalhaDeEntrada as e:
        print(f"AGENTE 02 PAROU — {e}", file=sys.stderr)
        return 2

    def slot_info(cid, motivo):
        if cid not in agenda:
            print(f"AGENTE 02 PAROU — slot {cid} do relatório do Agente 01 não "
                  f"está em agenda.csv", file=sys.stderr)
            sys.exit(2)
        a = agenda[cid]
        return {"slot": cid, "hora": a["hora"],
                "profissional_id": a["profissional_id"],
                "profissional": profissionais[a["profissional_id"]],
                "motivo": motivo}

    slots = [slot_info(c, "horário vago") for c in vagos_ids]
    slots += [slot_info(c, "risco ALTO de falta") for c in alto_ids]
    slots.sort(key=lambda s: (0 if s["motivo"] == "horário vago" else 1, s["hora"], s["slot"]))
    espera.sort(key=lambda e: (e["solicitacao"], e["espera_id"]))

    usados, propostas, sem_candidato = set(), [], []
    for s in slots:
        per = periodo(s["hora"])
        candidato = None
        for e in espera:
            if e["espera_id"] in usados:
                continue
            if e["profissional_id"] != s["profissional_id"]:
                continue
            if e["disponibilidade"] not in (per, "qualquer"):
                continue
            candidato = e
            break
        if candidato is None:
            sem_candidato.append(s)
            continue
        usados.add(candidato["espera_id"])
        propostas.append({**s, "espera_id": candidato["espera_id"],
                          "paciente": pacientes[candidato["paciente_id"]],
                          "solicitado": candidato["solicitacao"].strftime("%d/%m/%Y")})
    restante = [{"espera_id": e["espera_id"],
                 "paciente": pacientes[e["paciente_id"]]}
                for e in espera if e["espera_id"] not in usados]

    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, dia_alvo, propostas,
                                     sem_candidato, restante), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Propostas: {len(propostas)} | sem candidato: {len(sem_candidato)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
