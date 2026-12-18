# Projeto Clínicas de Saúde — B2A Agentes de IA

Empresa-modelo fictícia **Clínica Vida Plena** (clínica médica e
odontológica — dados sintéticos, somente administrativos) com a cadeia
principal de agentes construída e validada, no mesmo padrão do piloto da
Distribuidora Horizonte. Desenho de referência:
`~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-clinicas.md`
(17 agentes desenhados; aqui a cadeia principal de 6).

## A cadeia (ordem de execução)

| # | Agente | Arquivo | O que faz |
|---|---|---|---|
| 01 | Confirmação e Risco de Falta | `agentes/agente_01_confirmacao.py` | Classifica cada consulta da agenda de amanhã pelo risco de falta (confirmação × histórico) e lista os horários vagos |
| 02 | Lista de Espera e Encaixes | `agentes/agente_02_encaixes.py` | Propõe encaixes da lista de espera para vagos e risco ALTO, na ordem da lista |
| 03 | Autorizações | `agentes/agente_03_autorizacoes.py` | Acompanha solicitações aos convênios: vencendo, documento faltante (regra cadastrada), negadas para a equipe |
| 04 | Agendamento | `agentes/agente_04_agendamento.py` | Transforma encaixes APROVADOS por humano em reservas de horário (rascunho de agenda) |
| 05 | Recepção Digital | `agentes/agente_05_atendimento.py` | Responde dúvidas administrativas com textos oficiais; assunto clínico é sempre encaminhado |
| 06 | Gerente Orquestrador | `agentes/agente_06_orquestrador.py` | Confere os 5 relatórios (com fechamentos entre elos) e entrega o resumo do dia |

## Dados (sintéticos)

`python3 gerar_dados.py` recria `dados/`: 5 profissionais, 4 convênios
(1 não aceito), 20 pacientes, agenda de 18/12/2026 com 16 horários
(14 consultas + 2 vagos), 5 pessoas na lista de espera, 6 autorizações,
5 textos oficiais e 10 consultas simuladas. Casos plantados e gabarito em
`dados/gabarito_validacao.md` e `dados/gabarito.json`. A aprovação dos
encaixes (`dados/aprovacao_encaixes.csv`) é cenário de simulação rotulado.

## Validação

Um validador independente por agente em `validacao/validar_agente_0X.py`,
resultado real em `validacao/resultado_agente_0X.md`. **Status: 6/6
agentes validados sem divergências** — risco ALTO 4/MÉDIO 4/BAIXO 6,
4 encaixes propostos (3 aprovados), 6 autorizações (1 vencendo,
1 aguardando documento, 1 negada), 10 atendimentos (6 respondidos,
4 encaminhados).

## Fronteiras (absolutas neste segmento)

**Nenhum agente diagnostica, prescreve, define conduta ou opina sobre
sintoma, medicamento ou tratamento.** Assunto clínico no atendimento é
sempre encaminhado a humano, sem resposta de conteúdo. Os agentes cuidam
só da operação administrativa; autorizar é do convênio, contestar negada
é da equipe, contatar paciente é humano, e encaixe só vira reserva com
aprovação registrada. Falha de entrada = parar, nomear o erro, exit 2,
sem saída parcial.

Backlog do desenho (não construídos nesta fase): Faturamento de
Convênios, Contas a Receber/Pagar, Estoque de Insumos, Compras,
Pós-atendimento, Avaliações, Escalas, Documentos, BI e Qualidade de
Cadastro (dos 17 desenhados).
