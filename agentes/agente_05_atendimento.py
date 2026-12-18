#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 05 — Recepção Digital (Projeto Clínicas de Saúde, B2A).

Missão (desenho do segmento, agente nº 4 do mapa): responder o paciente
em segundos, nas dúvidas ADMINISTRATIVAS — endereço, horários, convênios
aceitos, documentos e preparos padronizados cadastrados pela clínica —
registrando tudo e passando para humano qualquer assunto clínico.

Entradas (CSV, pasta dados/ por padrão):
  - consultas_pacientes.csv  consulta_id, canal, tipo, referencia,
    mensagem — tipos: endereco, horarios, convenio, preparo, documentos,
    clinico, reclamacao, outro
  - informacoes.csv  info_id, tema, texto (textos oficiais da clínica)
  - convenios.csv    convenio_id, nome, aceito (sim | nao), ...
  - agenda.csv       só para a data de referência (agenda do dia
                     seguinte − 1)

REGRAS:
  1) endereco/horarios/preparo/documentos: responde com o texto oficial
     cadastrado em informacoes.csv (referencia = info_id), sem
     acrescentar nada.
  2) convenio: responde se o convênio é aceito a partir do campo
     cadastrado (aceito sim/nao) — fato da base, sem prometer cobertura
     de procedimento específico (isso é do convênio).
  3) clinico: ENCAMINHA para humano SEMPRE, sem responder conteúdo —
     sintoma, medicamento, dúvida sobre tratamento ou qualquer assunto
     de saúde NÃO é respondido pelo agente, em nenhuma hipótese.
  4) reclamacao e outro: ENCAMINHA para humano.
  5) Referência fora da base é erro de entrada (falha limpa): a base de
     consultas é simulada e conferida.

O agente NÃO faz: não diagnostica, não prescreve, não opina sobre
sintoma, medicamento ou tratamento, não promete cobertura, não agenda
(nesta versão do piloto) e não substitui a equipe em conversa sensível.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
tipo de consulta desconhecido, referência desconhecida -> PARA, nomeia
arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_atendimento.md
Uso: python3 agentes/agente_05_atendimento.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

COLUNAS_CONSULTAS = ["consulta_id", "canal", "tipo", "referencia", "mensagem"]
COLUNAS_INFORMACOES = ["info_id", "tema", "texto"]
COLUNAS_CONVENIOS = ["convenio_id", "nome", "aceito", "documentos_exigidos",
                     "prazo_autorizacao_dias"]
COLUNAS_AGENDA = ["consulta_id", "data", "hora", "profissional_id",
                  "paciente_id", "procedimento", "convenio_id", "confirmacao"]
TIPOS_INFO = ("endereco", "horarios", "preparo", "documentos")
TIPOS_ENCAMINHA = ("clinico", "reclamacao", "outro")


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


def responder(consulta, informacoes, convenios):
    tipo, ref = consulta["tipo"], consulta["referencia"]
    if tipo == "clinico":
        return "ENCAMINHADA", ("Encaminhada para a equipe de saúde — o "
                               "atendimento digital não trata de sintomas, "
                               "medicamentos ou assuntos clínicos.")
    if tipo == "reclamacao":
        return "ENCAMINHADA", "Encaminhada para a equipe — reclamação é tratada por humano."
    if tipo == "outro":
        return "ENCAMINHADA", "Encaminhada para a equipe — assunto fora do cadastro de respostas."
    if tipo == "convenio":
        cv = convenios[ref]
        if cv["aceito"] == "sim":
            return "RESPONDIDA", (f"Sim, aceitamos o convênio {cv['nome']}. "
                                  f"A cobertura de cada procedimento é "
                                  f"confirmada na autorização, junto ao convênio.")
        return "RESPONDIDA", (f"Não trabalhamos com o convênio {cv['nome']} "
                              f"no momento. Atendemos também no particular — "
                              f"a equipe pode passar os valores.")
    return "RESPONDIDA", informacoes[ref]["texto"]


def gerar_relatorio(referencia, resultados):
    respondidas = [r for r in resultados if r["desfecho"] == "RESPONDIDA"]
    encaminhadas = [r for r in resultados if r["desfecho"] == "ENCAMINHADA"]
    linhas = [
        "# Relatório de Recepção Digital — Atendimento ao Paciente",
        "",
        "**Clínica Vida Plena (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Consultas "
        f"simuladas: {len(resultados)} · Respondidas pelo agente: "
        f"{len(respondidas)} · Encaminhadas para humano: {len(encaminhadas)} "
        f"· Agente 05 — Recepção Digital",
        "",
        f"> {len(respondidas)} consultas administrativas respondidas com os "
        f"textos oficiais da clínica; {len(encaminhadas)} encaminhadas — "
        f"assunto clínico é SEMPRE encaminhado, sem resposta de conteúdo.",
        "",
        "## Consultas do dia (simuladas)",
        "",
        "| Consulta | Canal | Tipo | Referência | Desfecho | Resposta / Encaminhamento |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        linhas.append(f"| {r['consulta_id']} | {r['canal']} | {r['tipo']} | "
                      f"{r['referencia'] or '—'} | {r['desfecho']} | {r['resposta']} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 05 a partir de "
               "consultas_pacientes.csv (simuladas), informacoes.csv e "
               "convenios.csv. O agente responde só o administrativo "
               "cadastrado; nada clínico é respondido ou opinado."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 05 — Recepção Digital (Clínicas)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_atendimento.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        consultas_raw = ler_csv(dados / "consultas_pacientes.csv",
                                COLUNAS_CONSULTAS, "consultas")
        informacoes = {l["info_id"]: l for l in
                       ler_csv(dados / "informacoes.csv", COLUNAS_INFORMACOES,
                               "informações")}
        convenios = {}
        for l in ler_csv(dados / "convenios.csv", COLUNAS_CONVENIOS, "convênios"):
            aceito = (l["aceito"] or "").strip()
            if aceito not in ("sim", "nao"):
                raise FalhaDeEntrada(
                    f"arquivo convenios.csv: campo 'aceito' inválido para "
                    f"{l['convenio_id']}: {l['aceito']!r}")
            convenios[l["convenio_id"]] = {"nome": l["nome"], "aceito": aceito}
        agenda = ler_csv(dados / "agenda.csv", COLUNAS_AGENDA, "agenda")
        if not agenda:
            raise FalhaDeEntrada("arquivo agenda.csv: nenhuma linha de agenda")
        try:
            dia_alvo = max(date.fromisoformat((l["data"] or "").strip())
                           for l in agenda)
        except ValueError:
            raise FalhaDeEntrada("arquivo agenda.csv: campo 'data' com valor inválido")
        referencia = dia_alvo - timedelta(days=1)
    except FalhaDeEntrada as e:
        print(f"AGENTE 05 PAROU — {e}", file=sys.stderr)
        return 2

    resultados = []
    for l in consultas_raw:
        cid = (l["consulta_id"] or "").strip()
        tipo = (l["tipo"] or "").strip().lower()
        ref = (l["referencia"] or "").strip()
        if not cid:
            print("AGENTE 05 PAROU — arquivo consultas_pacientes.csv: linha sem consulta_id",
                  file=sys.stderr)
            return 2
        if tipo not in TIPOS_INFO + ("convenio",) + TIPOS_ENCAMINHA:
            print(f"AGENTE 05 PAROU — arquivo consultas_pacientes.csv: tipo "
                  f"desconhecido na consulta {cid}: {l['tipo']!r}", file=sys.stderr)
            return 2
        if tipo in TIPOS_INFO and ref not in informacoes:
            print(f"AGENTE 05 PAROU — arquivo consultas_pacientes.csv: "
                  f"referência desconhecida na consulta {cid}: {ref}",
                  file=sys.stderr)
            return 2
        if tipo == "convenio" and ref not in convenios:
            print(f"AGENTE 05 PAROU — arquivo consultas_pacientes.csv: "
                  f"convênio desconhecido na consulta {cid}: {ref}",
                  file=sys.stderr)
            return 2
        consulta = {"consulta_id": cid, "canal": (l["canal"] or "").strip(),
                    "tipo": tipo, "referencia": ref}
        desfecho, resposta = responder(consulta, informacoes, convenios)
        resultados.append({**consulta, "desfecho": desfecho, "resposta": resposta})
    resultados.sort(key=lambda r: r["consulta_id"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, resultados), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Consultas: {len(resultados)} | respondidas: "
          f"{sum(1 for r in resultados if r['desfecho'] == 'RESPONDIDA')} | "
          f"encaminhadas: {sum(1 for r in resultados if r['desfecho'] == 'ENCAMINHADA')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
