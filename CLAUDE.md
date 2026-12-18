# CLAUDE.md — Projeto Clínicas de Saúde (B2A)

Contexto para continuar este projeto (leia antes de mexer).

## O que é

Cadeia principal de agentes de IA para o segmento Clínicas de Saúde da
B2A, sobre a empresa-modelo fictícia **Clínica Vida Plena**. Dados 100%
sintéticos e SOMENTE administrativos (agenda, confirmação, autorização,
documentos) — nenhum dado clínico existe na base. Desenho completo do
segmento (17 agentes):
`~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-clinicas.md`.
Padrão herdado do piloto: `~/workspace/b2a/distribuidora-horizonte/`.

## Estado atual (18/12/2026)

- **6/6 agentes da cadeia principal construídos e VALIDADOS sem
  divergências** (ver `validacao/resultado_agente_0X.md`).
- Números da rodada de referência (agenda 18/12/2026): 14 consultas,
  risco ALTO 4 · MÉDIO 4 · BAIXO 6, 2 vagos; 4 encaixes propostos,
  3 aprovados; 6 autorizações (1 vencendo, 1 aguardando documento,
  1 negada); 10 atendimentos (6 respondidos, 4 encaminhados).

## Como rodar

```bash
python3 gerar_dados.py
python3 agentes/agente_01_confirmacao.py
python3 agentes/agente_02_encaixes.py
python3 agentes/agente_03_autorizacoes.py
python3 agentes/agente_04_agendamento.py  # exige dados/aprovacao_encaixes.csv
python3 agentes/agente_05_atendimento.py
python3 agentes/agente_06_orquestrador.py
python3 validacao/validar_agente_01.py    # ... até o 06
```

## Convenções (não quebrar)

- Python somente biblioteca padrão; comentários e textos em pt-BR.
- Falha limpa: entrada ausente/inválida = parar, nomear arquivo/campo,
  exit 2, NENHUM relatório parcial.
- **Fronteira clínica absoluta: nenhum agente diagnostica, prescreve ou
  opina sobre saúde. Tipo de consulta "clinico" é SEMPRE encaminhado,
  sem conteúdo. Não criar campos clínicos na base (diagnóstico, sintoma,
  prontuário) — a base é administrativa por desenho.**
- Risco de falta: ALTO = sem_resposta e faltas >= 2; MÉDIO = pendente ou
  sem_resposta com 1 falta; BAIXO = demais. Dia-alvo = maior data da
  agenda; referência = dia-alvo − 1.
- Encaixes: vagos primeiro, depois risco ALTO; mesmo profissional;
  disponibilidade compatível com o período (manha < 12h); ordem de
  solicitação; proposta não é agendamento — vira reserva (rascunho) só
  com aprovação registrada no Agente 04.
- Autorizações: faltantes = exigidos do convênio − enviados; vencendo =
  pendente com limite <= referência + 2 dias (referência = maior
  data_solicitacao); negada é só registrada — contestar é humano.
- Gabarito em `dados/gabarito.json` (+ `.md`); `dados/aprovacao_encaixes.csv`
  é cenário de simulação rotulado, não gerado pelo gerador.
- Ao alterar um agente: rodar o validador dele E o do Agente 06.

## Próximos passos sugeridos

1. Backlog do desenho: Faturamento de Convênios (guias a partir das
   autorizações liberadas), Estoque de Insumos e Compras, Pós-atendimento.
2. Publicação (GitHub/LinkedIn) é fase posterior, após validação — não
   publicar sem instrução expressa.
