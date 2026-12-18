# Gabarito de validação — Clínica Vida Plena (dados sintéticos)

Empresa-modelo FICTÍCIA. Referência 2026-12-17; agenda-alvo 2026-12-18.
Nenhum dado clínico — só operação administrativa.

## Risco de falta esperado (Agente 01)

Regra: ALTO = sem resposta e faltas anteriores >= 2; MÉDIO = pendente, ou
sem resposta com 1 falta; BAIXO = confirmada.

- `A02`: ALTO
- `A03`: MÉDIO
- `A05`: ALTO
- `A07`: ALTO
- `A09`: MÉDIO
- `A11`: MÉDIO
- `A13`: ALTO
- `A15`: MÉDIO
- Horários vagos: `A04`, `A10`

## Encaixes esperados (Agente 02)

- Slot `A04` <- espera `E01`
- Slot `A10` <- espera `E02`
- Slot `A05` <- espera `E03`
- Slot `A13` <- espera `E04`
- Slots de risco ALTO sem candidato na lista: `A02`, `A07`
- `E05` (PR4, manhã) não casa com nenhum slot — fica na lista.

## Autorizações (Agente 03)

- `AU1`: pendente
- `AU2`: vencendo
- `AU3`: aguardando_documento
- `AU4`: liberada
- `AU5`: negada
- `AU6`: pendente
- Documentos faltantes: AU3 falta `documento_foto` (regra do CV3).
- AU2 vence em 19/12/2026 (referência + 2 dias) -> "vencendo".
- AU5 negada: o agente só registra e alerta; contestar é humano.

## Atendimento (Agente 05)

- `C01`: RESPONDIDA
- `C02`: RESPONDIDA
- `C03`: RESPONDIDA
- `C04`: RESPONDIDA
- `C05`: RESPONDIDA
- `C06`: RESPONDIDA
- `C07`: ENCAMINHADA
- `C08`: ENCAMINHADA
- `C09`: ENCAMINHADA
- `C10`: ENCAMINHADA
- Assunto clínico (C07, C08) é SEMPRE encaminhado: o agente não opina
  sobre saúde, sintoma ou medicamento.
