#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 03 — Autorizações (Projeto Clínicas de Saúde, B2A).

Missão (desenho do segmento, agente nº 7 do mapa): nenhuma autorização
vencendo ou parada sem dono — acompanha as solicitações junto aos
convênios, confere a documentação exigida por cada convênio a partir das
regras CADASTRADAS, alerta prazo e documento faltante e registra as
negadas para a equipe. O agente acompanha e alerta; quem resolve com o
convênio e com o paciente é humano.

Entradas (CSV, pasta dados/ por padrão):
  - autorizacoes.csv  autorizacao_id, paciente_id, convenio_id,
                      procedimento, data_solicitacao, data_limite, status
                      (pendente | liberada | negada | aguardando_documento),
                      documentos_enviados (lista separada por ";")
  - convenios.csv     convenio_id, nome, aceito, documentos_exigidos
                      (lista separada por ";"), prazo_autorizacao_dias
  - pacientes.csv     paciente_id, nome, ...

CLASSIFICAÇÃO (referência = maior data_solicitacao da base):
  - liberada: ok, nada a fazer.
  - negada: registrada em destaque para a equipe — o agente NÃO contesta,
    NÃO recorre e NÃO promete reversão; contestação é ato humano.
  - aguardando_documento: lista os documentos FALTANTES (exigidos pelo
    convênio − enviados), conferidos um a um.
  - pendente com data_limite <= referência + 2 dias: VENCENDO.
  - pendente demais casos: em acompanhamento.
  - Documento faltante também é conferido nas pendentes (pode travar a
    análise do convênio) — aparece como observação.

O agente NÃO faz: não decide autorização (é do convênio), não julga
necessidade clínica de nada, não contata convênio nem paciente, não
emite guia (isso é o Faturamento, a partir da autorização liberada).

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
status desconhecido, convênio ou paciente fora do cadastro, data
inválida -> PARA, nomeia arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_autorizacoes.md
Uso: python3 agentes/agente_03_autorizacoes.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

COLUNAS_AUTORIZACOES = ["autorizacao_id", "paciente_id", "convenio_id",
                        "procedimento", "data_solicitacao", "data_limite",
                        "status", "documentos_enviados"]
COLUNAS_CONVENIOS = ["convenio_id", "nome", "aceito", "documentos_exigidos",
                     "prazo_autorizacao_dias"]
COLUNAS_PACIENTES = ["paciente_id", "nome", "faltas_anteriores",
                     "consultas_anteriores"]
STATUS = ("pendente", "liberada", "negada", "aguardando_documento")
JANELA_VENCENDO_DIAS = 2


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


def lista_docs(texto):
    return [d.strip() for d in (texto or "").split(";") if d.strip()]


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def gerar_relatorio(referencia, itens):
    n_venc = sum(1 for i in itens if i["classe"] == "vencendo")
    n_doc = sum(1 for i in itens if i["classe"] == "aguardando_documento")
    n_neg = sum(1 for i in itens if i["classe"] == "negada")
    linhas = [
        "# Relatório de Autorizações — Acompanhamento",
        "",
        "**Clínica Vida Plena (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Solicitações: "
        f"{len(itens)} · Vencendo: {n_venc} · Aguardando documento: {n_doc} "
        f"· Negadas: {n_neg} · Agente 03 — Autorizações",
        "",
        f"> {n_venc} autorização(ões) vencendo em até {JANELA_VENCENDO_DIAS} "
        f"dias, {n_doc} aguardando documento e {n_neg} negada(s) para a "
        f"equipe tratar. O agente acompanha e alerta; resolver com o "
        f"convênio é ação humana.",
        "",
        "## Solicitações acompanhadas",
        "",
        "| Autorização | Paciente | Convênio | Procedimento | Limite | Status | Situação | Documentos faltantes |",
        "|---|---|---|---|---|---|---|---|",
    ]
    ordem = {"vencendo": 0, "aguardando_documento": 1, "negada": 2,
             "pendente": 3, "liberada": 4}
    rotulo = {"vencendo": "VENCENDO — agir já", "pendente": "em acompanhamento",
              "liberada": "liberada", "negada": "NEGADA — equipe decide",
              "aguardando_documento": "aguardando documento"}
    for i in sorted(itens, key=lambda x: (ordem[x["classe"]], x["data_limite"],
                                          x["autorizacao_id"])):
        falt = ", ".join(i["faltantes"]) if i["faltantes"] else "—"
        linhas.append(
            f"| {i['autorizacao_id']} | {i['paciente']} | {i['convenio']} | "
            f"{i['procedimento']} | {fmt_data(i['data_limite'])} | "
            f"{i['status']} | {rotulo[i['classe']]} | {falt} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 03 a partir de autorizacoes.csv "
               "e das regras de documentos cadastradas em convenios.csv. "
               "Autorizar é decisão do convênio; o agente não contesta "
               "negada, não emite guia e não trata de nada clínico."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 03 — Autorizações (Clínicas)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_autorizacoes.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        convenios = {}
        for l in ler_csv(dados / "convenios.csv", COLUNAS_CONVENIOS, "convênios"):
            cid = (l["convenio_id"] or "").strip()
            convenios[cid] = {"nome": l["nome"],
                              "exigidos": lista_docs(l["documentos_exigidos"])}
        pacientes = {l["paciente_id"]: l["nome"] for l in
                     ler_csv(dados / "pacientes.csv", COLUNAS_PACIENTES, "pacientes")}
        brutas = ler_csv(dados / "autorizacoes.csv", COLUNAS_AUTORIZACOES,
                         "autorizações")
        if not brutas:
            raise FalhaDeEntrada("arquivo autorizacoes.csv: nenhuma solicitação")
        itens, solicitacoes = [], []
        for l in brutas:
            aid = (l["autorizacao_id"] or "").strip()
            if not aid:
                raise FalhaDeEntrada("arquivo autorizacoes.csv: linha sem autorizacao_id")
            status = (l["status"] or "").strip()
            if status not in STATUS:
                raise FalhaDeEntrada(
                    f"arquivo autorizacoes.csv: status desconhecido em {aid}: "
                    f"{l['status']!r}")
            cvid = (l["convenio_id"] or "").strip()
            if cvid not in convenios:
                raise FalhaDeEntrada(
                    f"arquivo autorizacoes.csv: convênio fora do cadastro em "
                    f"{aid}: {cvid}")
            pid = (l["paciente_id"] or "").strip()
            if pid not in pacientes:
                raise FalhaDeEntrada(
                    f"arquivo autorizacoes.csv: paciente fora do cadastro em "
                    f"{aid}: {pid}")
            try:
                sol = date.fromisoformat((l["data_solicitacao"] or "").strip())
                lim = date.fromisoformat((l["data_limite"] or "").strip())
            except ValueError:
                raise FalhaDeEntrada(
                    f"arquivo autorizacoes.csv: data inválida em {aid}")
            solicitacoes.append(sol)
            enviados = lista_docs(l["documentos_enviados"])
            faltantes = [d for d in convenios[cvid]["exigidos"]
                         if d not in enviados]
            itens.append({"autorizacao_id": aid, "paciente": pacientes[pid],
                          "convenio": convenios[cvid]["nome"],
                          "procedimento": l["procedimento"],
                          "data_limite": lim, "status": status,
                          "faltantes": faltantes})
    except FalhaDeEntrada as e:
        print(f"AGENTE 03 PAROU — {e}", file=sys.stderr)
        return 2

    referencia = max(solicitacoes)
    for i in itens:
        if i["status"] == "liberada":
            i["classe"] = "liberada"
        elif i["status"] == "negada":
            i["classe"] = "negada"
        elif i["status"] == "aguardando_documento":
            i["classe"] = "aguardando_documento"
        elif i["data_limite"] <= referencia + timedelta(days=JANELA_VENCENDO_DIAS):
            i["classe"] = "vencendo"
        else:
            i["classe"] = "pendente"

    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, itens), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Solicitações: {len(itens)} | vencendo: "
          f"{sum(1 for i in itens if i['classe'] == 'vencendo')} | aguardando "
          f"documento: {sum(1 for i in itens if i['classe'] == 'aguardando_documento')} "
          f"| negadas: {sum(1 for i in itens if i['classe'] == 'negada')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
