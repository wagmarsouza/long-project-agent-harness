# VeriMission Control 8.6 — rastreamento da preview

Plano e critérios de aceite: [v86-plan.md](v86-plan.md). Os marcadores abaixo distinguem
a implementação da preview do trabalho que ainda exige validação adicional.
Trilha de domínio coordenada: [Decompile 5.0](v86-disasmledger-plan.md), D01–D08.
Auditoria de fontes e complementos: [v86-competitive-audit.md](v86-competitive-audit.md).

- [x] T01 — Fixar baseline 8.5 e registrar testes, versões e superfícies afetadas.
- [x] T02 — Definir `wake-plan`/`wake-register`/`wake-execute`, revisão da missão separada da revisão de store, dependências e pendências humanas locais.
- [x] T08 — Reserva atômica de `ready`, recibos `pending/observed/failed/unknown`, reconciliação e recusa de repetição idêntica.
- [x] T03 — Gate opt-in de revisão com estados explícitos por critério; somente `pass` satisfaz.
- [x] T04 — Bundle do candidato com arquivos e checks vinculados.
- [x] T05 — Importar parecer de ator distinto, vinculado ao bundle, com achados e evidências hasheadas; identidade do ator segue não autenticada.
- [x] T06 — Integrar gate em `close verified` sem pausar wakes autorizadas.
- [ ] T07 — Fortalecer red-before e controle negativo com execução independente, não apenas recibo atestado pelo revisor.
- [ ] T09 — Completar comparação de portabilidade Windows/Linux/macOS e cenários 8.5/8.6 em CI remoto.
- [ ] T10 — Publicar pacote e verificar descoberta em índices após CI remoto.

Checkpoints: F0 após T02; F1 após T08; F2 após T04; F3 após T06;
F4 após T07; F5 após T10. T07 depende de T03 e pode começar enquanto T04–T06 avançam.
F1 requer também D02–D04 para provar decodificação real em wakes consecutivas.
