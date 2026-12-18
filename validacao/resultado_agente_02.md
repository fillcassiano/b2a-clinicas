# Resultado da validação — Agente 02 (Lista de Espera e Encaixes) — Clínicas

Data: 18/12/2026 · Validador: `validacao/validar_agente_02.py` (independente)

## Resultado real da rodada

- Propostas de encaixe: **4** — A04←E01, A10←E02, A05←E03, A13←E04 (== gabarito)
- Slots sem candidato: **2** (A02 e A07, risco ALTO — a espera compatível já tinha sido proposta)
- Quem fica na lista: **E05** (PR4 manhã, sem slot compatível)

## Conferências do validador

- ✔ Casamento recalculado das regras (vagos primeiro, mesmo profissional, período, ordem de solicitação)
- ✔ Repetibilidade · ✔ Falha limpa sem lista_espera.csv (exit 2)
- Nota de construção: um bug de parser (a palavra "Consulta" do procedimento filtrava linhas do relatório do Agente 01) foi encontrado e corrigido antes da validação final.

**Veredito: Agente 02 de Clínicas aprovado, sem divergências.**
