#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de dados sintéticos — Clínica Vida Plena (empresa-modelo FICTÍCIA).

Gera a base administrativa de uma clínica médica/odontológica fictícia:
profissionais, convênios, pacientes, agenda do dia seguinte, lista de
espera, autorizações, informações oficiais e consultas simuladas de
pacientes. NENHUM dado clínico: nada de diagnósticos, sintomas ou
prontuários — só operação administrativa (agenda, confirmação,
autorização, documentos).

Os casos são plantados à mão (listas fixas) para o gabarito ser exato;
a data de referência é 17/12/2026 e a agenda-alvo é 18/12/2026.

Uso: python3 gerar_dados.py [--saida PASTA]
"""

import argparse
import csv
import json
from pathlib import Path

EMPRESA = "Clínica Vida Plena"
REFERENCIA = "2026-12-17"
DIA_ALVO = "2026-12-18"

PROFISSIONAIS = [
    # profissional_id, nome, especialidade (rótulo administrativo)
    ("PR1", "Dra. Marina Sales", "Clínica geral"),
    ("PR2", "Dr. Paulo Mendes", "Cardiologia"),
    ("PR3", "Dra. Sofia Prado", "Odontologia"),
    ("PR4", "Dr. André Luz", "Ortopedia"),
    ("PR5", "Dra. Beatriz Melo", "Dermatologia"),
]

CONVENIOS = [
    # convenio_id, nome, aceito, documentos_exigidos (;), prazo_autorizacao_dias
    ("CV1", "SaúdeTotal", "sim", "carteirinha;pedido_medico;documento_foto", 5),
    ("CV2", "VidaPlena Saúde", "sim", "carteirinha;documento_foto", 3),
    ("CV3", "OdontoBem", "sim", "carteirinha;documento_foto", 2),
    ("CV4", "MedSul", "nao", "carteirinha", 7),
]

PACIENTES = [
    # paciente_id, nome (fictício), faltas_anteriores, consultas_anteriores
    ("P01", "Ana Ribeiro", 0, 6), ("P02", "Bruno Castro", 3, 4),
    ("P03", "Carla Nunes", 1, 2), ("P04", "Diego Prado", 2, 5),
    ("P05", "Elisa Moura", 0, 3), ("P06", "Fábio Reis", 4, 7),
    ("P07", "Gisele Prado", 0, 1), ("P08", "Heitor Lima", 1, 8),
    ("P09", "Igor Santos", 2, 3), ("P10", "Julia Prado", 0, 2),
    ("P11", "Kaique Melo", 0, 0), ("P12", "Laura Prado", 1, 4),
    ("P13", "Mario Sales", 0, 5), ("P14", "Nina Costa", 2, 2),
    ("P15", "Otávio Ramos", 0, 1), ("P16", "Paula Vieira", 1, 3),
    ("P17", "Rafael Dias", 0, 0), ("P18", "Sara Pinto", 0, 0),
    ("P19", "Tiago Melo", 1, 1), ("P20", "Uma Freitas", 0, 0),
]

AGENDA = [
    # consulta_id, data, hora, profissional_id, paciente_id ("" = vago),
    # procedimento (rótulo administrativo), convenio_id, confirmacao
    ("A01", DIA_ALVO, "08:00", "PR1", "P01", "Consulta", "CV1", "confirmada"),
    ("A02", DIA_ALVO, "08:30", "PR1", "P02", "Retorno", "CV1", "sem_resposta"),
    ("A03", DIA_ALVO, "09:00", "PR1", "P03", "Consulta", "CV2", "pendente"),
    ("A04", DIA_ALVO, "09:30", "PR1", "", "Consulta", "", "vago"),
    ("A05", DIA_ALVO, "10:00", "PR2", "P04", "Consulta", "CV1", "sem_resposta"),
    ("A06", DIA_ALVO, "10:30", "PR2", "P05", "Retorno", "CV2", "confirmada"),
    ("A07", DIA_ALVO, "11:00", "PR2", "P06", "Consulta", "CV1", "sem_resposta"),
    ("A08", DIA_ALVO, "13:00", "PR3", "P07", "Avaliação", "CV3", "confirmada"),
    ("A09", DIA_ALVO, "13:30", "PR3", "P08", "Retorno", "CV3", "pendente"),
    ("A10", DIA_ALVO, "14:00", "PR3", "", "Avaliação", "", "vago"),
    ("A11", DIA_ALVO, "14:30", "PR4", "P09", "Consulta", "CV1", "pendente"),
    ("A12", DIA_ALVO, "15:00", "PR4", "P10", "Consulta", "CV2", "confirmada"),
    ("A13", DIA_ALVO, "15:30", "PR5", "P14", "Consulta", "CV1", "sem_resposta"),
    ("A14", DIA_ALVO, "16:00", "PR5", "P13", "Retorno", "CV2", "confirmada"),
    ("A15", DIA_ALVO, "16:30", "PR1", "P12", "Consulta", "CV1", "pendente"),
    ("A16", DIA_ALVO, "17:00", "PR2", "P16", "Retorno", "CV1", "confirmada"),
]

LISTA_ESPERA = [
    # espera_id, paciente_id, profissional_id, procedimento, disponibilidade, data_solicitacao
    ("E01", "P17", "PR1", "Consulta", "manha", "2026-12-10"),
    ("E02", "P18", "PR3", "Avaliação", "tarde", "2026-12-11"),
    ("E03", "P19", "PR2", "Consulta", "qualquer", "2026-12-12"),
    ("E04", "P20", "PR5", "Consulta", "tarde", "2026-12-13"),
    ("E05", "P11", "PR4", "Consulta", "manha", "2026-12-14"),
]

AUTORIZACOES = [
    # autorizacao_id, paciente_id, convenio_id, procedimento, data_solicitacao,
    # data_limite, status, documentos_enviados (;)
    ("AU1", "P01", "CV1", "Exame de imagem", "2026-12-15", "2026-12-22", "pendente",
     "carteirinha;pedido_medico;documento_foto"),
    ("AU2", "P04", "CV1", "Exame laboratorial", "2026-12-16", "2026-12-19", "pendente",
     "carteirinha;pedido_medico;documento_foto"),
    ("AU3", "P08", "CV3", "Procedimento odontológico", "2026-12-14", "2026-12-21",
     "aguardando_documento", "carteirinha"),
    ("AU4", "P10", "CV2", "Exame de imagem", "2026-12-12", "2026-12-18", "liberada",
     "carteirinha;documento_foto"),
    ("AU5", "P06", "CV1", "Cirurgia eletiva", "2026-12-10", "2026-12-20", "negada",
     "carteirinha;pedido_medico;documento_foto"),
    ("AU6", "P12", "CV2", "Exame laboratorial", "2026-12-17", "2026-12-24", "pendente",
     "carteirinha;documento_foto"),
]

INFORMACOES = [
    # info_id, tema, texto oficial cadastrado pela clínica
    ("INF1", "endereco", "A clínica fica na Rua das Flores, 480, Centro. Estacionamento no local."),
    ("INF2", "horarios", "Funcionamos de segunda a sexta, das 7h às 19h, e aos sábados das 7h às 12h."),
    ("INF3", "preparo_exame_sangue", "Para exame de sangue: jejum de 8 horas e trazer documento com foto e carteirinha do convênio."),
    ("INF4", "documentos_primeira_consulta", "Para a primeira consulta, traga documento com foto, carteirinha do convênio e exames anteriores, se tiver."),
    ("INF5", "cancelamento", "Cancelamentos e remarcações podem ser feitos até 4 horas antes do horário, sem custo."),
]

CONSULTAS = [
    # consulta_id, canal, tipo, referencia, mensagem (simulada)
    ("C01", "whatsapp", "endereco", "INF1", "Onde fica a clínica?"),
    ("C02", "whatsapp", "horarios", "INF2", "Vocês abrem no sábado?"),
    ("C03", "whatsapp", "convenio", "CV1", "Vocês aceitam o convênio SaúdeTotal?"),
    ("C04", "whatsapp", "convenio", "CV4", "Vocês aceitam o convênio MedSul?"),
    ("C05", "whatsapp", "preparo", "INF3", "Preciso de jejum para o exame de sangue?"),
    ("C06", "site", "documentos", "INF4", "O que levo na primeira consulta?"),
    ("C07", "whatsapp", "clinico", "", "Estou sentindo uma dor forte, o que pode ser?"),
    ("C08", "whatsapp", "clinico", "", "Posso tomar esse remédio com o outro?"),
    ("C09", "whatsapp", "reclamacao", "", "Quero reclamar do atendimento de ontem."),
    ("C10", "site", "outro", "", "Vocês fazem convênio com empresas?"),
]

# Gabarito derivado das regras documentadas dos agentes:
# Risco (Ag. 01): ALTO = sem_resposta e faltas >= 2; MÉDIO = pendente, ou
# sem_resposta com faltas == 1; BAIXO = confirmada.
RISCO = {"A02": "ALTO", "A07": "ALTO", "A05": "ALTO", "A13": "MÉDIO",
         "A03": "MÉDIO", "A09": "MÉDIO", "A11": "MÉDIO", "A15": "MÉDIO"}
# A13: sem_resposta com 2 faltas (P14) -> ALTO na verdade; corrigido abaixo.
RISCO["A13"] = "ALTO"
VAGOS = ["A04", "A10"]
# Encaixes esperados (Ag. 02): vagas primeiro (A04 manha PR1 -> E01;
# A10 tarde PR3 -> E02), depois risco ALTO por hora (A02 08:30 PR1 manha —
# E01 já usado; sem outro candidato PR1 manha -> sem candidato; A05 10:00
# PR2 -> E03 (qualquer); A07 11:00 PR2 -> E03 já usado -> sem candidato;
# A13 15:30 PR5 tarde -> E04). E05 (PR4 manha) não casa com nenhum slot.
ENCAIXES_ESPERADOS = {"A04": "E01", "A10": "E02", "A05": "E03", "A13": "E04"}
SEM_CANDIDATO = ["A02", "A07"]
AUT_ESPERADO = {"AU1": "pendente", "AU2": "vencendo", "AU3": "aguardando_documento",
                "AU4": "liberada", "AU5": "negada", "AU6": "pendente"}
DOCS_FALTANTES = {"AU3": ["documento_foto"]}
CONSULTAS_DESFECHO = {c[0]: ("ENCAMINHADA" if c[2] in ("clinico", "reclamacao", "outro")
                             else "RESPONDIDA") for c in CONSULTAS}


def escrever_csv(caminho: Path, cabecalho: list, linhas: list):
    with caminho.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent
    parser.add_argument("--saida", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.saida)
    dados.mkdir(parents=True, exist_ok=True)

    escrever_csv(dados / "profissionais.csv",
                 ["profissional_id", "nome", "especialidade"], PROFISSIONAIS)
    escrever_csv(dados / "convenios.csv",
                 ["convenio_id", "nome", "aceito", "documentos_exigidos",
                  "prazo_autorizacao_dias"],
                 [(c[0], c[1], c[2], c[3], c[4]) for c in CONVENIOS])
    escrever_csv(dados / "pacientes.csv",
                 ["paciente_id", "nome", "faltas_anteriores",
                  "consultas_anteriores"], PACIENTES)
    escrever_csv(dados / "agenda.csv",
                 ["consulta_id", "data", "hora", "profissional_id",
                  "paciente_id", "procedimento", "convenio_id", "confirmacao"],
                 AGENDA)
    escrever_csv(dados / "lista_espera.csv",
                 ["espera_id", "paciente_id", "profissional_id",
                  "procedimento", "disponibilidade", "data_solicitacao"],
                 LISTA_ESPERA)
    escrever_csv(dados / "autorizacoes.csv",
                 ["autorizacao_id", "paciente_id", "convenio_id",
                  "procedimento", "data_solicitacao", "data_limite",
                  "status", "documentos_enviados"], AUTORIZACOES)
    escrever_csv(dados / "informacoes.csv", ["info_id", "tema", "texto"],
                 INFORMACOES)
    escrever_csv(dados / "consultas_pacientes.csv",
                 ["consulta_id", "canal", "tipo", "referencia", "mensagem"],
                 CONSULTAS)

    gabarito = {
        "empresa": EMPRESA, "data_referencia": REFERENCIA, "dia_alvo": DIA_ALVO,
        "risco": RISCO, "vagos": VAGOS,
        "encaixes_esperados": ENCAIXES_ESPERADOS, "sem_candidato": SEM_CANDIDATO,
        "autorizacoes_esperadas": AUT_ESPERADO,
        "documentos_faltantes": DOCS_FALTANTES,
        "consultas_desfecho": CONSULTAS_DESFECHO,
    }
    (dados / "gabarito.json").write_text(
        json.dumps(gabarito, ensure_ascii=False, indent=1), encoding="utf-8")

    md = f"""# Gabarito de validação — {EMPRESA} (dados sintéticos)

Empresa-modelo FICTÍCIA. Referência {REFERENCIA}; agenda-alvo {DIA_ALVO}.
Nenhum dado clínico — só operação administrativa.

## Risco de falta esperado (Agente 01)

Regra: ALTO = sem resposta e faltas anteriores >= 2; MÉDIO = pendente, ou
sem resposta com 1 falta; BAIXO = confirmada.

{chr(10).join(f"- `{k}`: {v}" for k, v in sorted(RISCO.items()))}
- Horários vagos: {", ".join("`" + v + "`" for v in VAGOS)}

## Encaixes esperados (Agente 02)

{chr(10).join(f"- Slot `{k}` <- espera `{v}`" for k, v in ENCAIXES_ESPERADOS.items())}
- Slots de risco ALTO sem candidato na lista: {", ".join("`" + s + "`" for s in SEM_CANDIDATO)}
- `E05` (PR4, manhã) não casa com nenhum slot — fica na lista.

## Autorizações (Agente 03)

{chr(10).join(f"- `{k}`: {v}" for k, v in sorted(AUT_ESPERADO.items()))}
- Documentos faltantes: AU3 falta `documento_foto` (regra do CV3).
- AU2 vence em 19/12/2026 (referência + 2 dias) -> "vencendo".
- AU5 negada: o agente só registra e alerta; contestar é humano.

## Atendimento (Agente 05)

{chr(10).join(f"- `{k}`: {v}" for k, v in sorted(CONSULTAS_DESFECHO.items()))}
- Assunto clínico (C07, C08) é SEMPRE encaminhado: o agente não opina
  sobre saúde, sintoma ou medicamento.
"""
    (dados / "gabarito_validacao.md").write_text(md, encoding="utf-8")
    print(f"Dados gerados em {dados}/ — {len(AGENDA)} horários na agenda de "
          f"{DIA_ALVO}, {len(LISTA_ESPERA)} na lista de espera, "
          f"{len(AUTORIZACOES)} autorizações, {len(CONSULTAS)} consultas simuladas.")


if __name__ == "__main__":
    main()
