# Auditoria de mecanismos concorrentes — VeriMission 8.6 e Decompile 5.0

Estado: revisão de desenho, 10/12/2026. O anexo comparativo do usuário foi relido e
trechos de código, testes ou skills das fontes abaixo foram inspecionados em commits
fixados. Não houve execução das suítes externas nem auditoria integral de cada repositório.
O que se propõe aqui é adaptação de princípios; nenhum código concorrente foi copiado.

## Conclusão da revisão

O plano anterior já cobria auditoria independente, default-fail, vínculo ao candidato,
testes discriminantes, detecção de repetição, backend RE e paridade. A leitura direta revelou
sete complementos que melhoram especialmente a autonomia sem enfraquecer a evidência:

1. **Reserva atômica da unidade pronta.** Selecionar `ready`, atribuir a uma wake e registrar
   a revisão do estado na mesma transação curta. Evita que wakes concorrentes executem a
   mesma operação; a reserva não mantém o lock durante o decode. Inspirado no
   [`ReadyClaimer`](https://github.com/gastownhall/beads/blob/fe6d3ca86ee1e9094861287a89946509d819f38d/issueops/readyclaimer.go)
   do Beads. O YAML do VeriMission já possui lock portátil e revisão; reutilizá-los.
2. **Ciclo de efeito recuperável.** Escrever `pending` antes da ação, depois `completed`
   com observação, ou `unknown` quando a resposta se perde. Classificar a ação como pura,
   reversível no workspace, externa idempotente ou externa não repetível. Só repetir
   automaticamente quando a classe e a reconciliação permitirem. A tentativa incerta de
   uma unidade não impede trabalhar em outra pronta. Evidência:
   [Citadel, operação e recuperação](https://github.com/SethGammon/Citadel/blob/3c317a0bf13f147efaa695db7c24117349119d07/docs/OPERATION_RECOVERY.md).
3. **Falha tipada e recuperação específica.** Distinguir timeout do host, timeout do backend,
   ferramenta ausente, falha do alvo, saída inválida e limpeza incompleta. Um timeout do host
   não prova que o backend parou; seu recibo fica `unknown` até reconciliação. A
   [escada de recuperação da REA](https://github.com/morluto/rea/blob/7a22ed85680037153832a72825d93ef92f6b43cc/.agents/skills/reverse-engineer-anything/references/connection-and-recovery.md)
   explicita essa diferença. O desbloqueio escolhe reparo ou outra faixa, sem retry cego.
4. **Escopo real da observação.** Para claims e sobretudo negativas, registrar universo,
   faixas inspecionadas, saídas efetivamente vistas, varreduras programáticas, lacunas e
   truncamento. “Não encontrei chamadas” só vale no conjunto varrido. A distinção entre
   dados carregados, exibidos e examinados vem do
   [Prime Agent](https://github.com/PrimeIntellect-ai/prime-agent/blob/04c031cc2f4178bf41842f3635ca6b644316f4b6/skills/rlm-review-evidence/SKILL.md);
   a delimitação de inferências e negativas é concreta na
   [skill da Speedrunlab](https://github.com/Speedrunlab/reverse-engineer-anything/blob/315d033c94acb08cf2155a7cf08144c138f15136/SKILL.md).
5. **Cadeia de alvos extraídos.** Em firmware ou pacote, a faixa decodificada pode pertencer
   a uma imagem filha. Guardar hash/offset do contêiner pai, receita e versão da extração,
   hash/tamanho do filho e endereço dentro do filho. Roteamento por bytes e camadas foi
   observado na [Speedrunlab](https://github.com/Speedrunlab/reverse-engineer-anything/blob/315d033c94acb08cf2155a7cf08144c138f15136/SKILL.md)
   e na [skill REA](https://github.com/morluto/rea/blob/7a22ed85680037153832a72825d93ef92f6b43cc/.agents/skills/reverse-engineer-anything/SKILL.md).
   A identidade binária já existe no DisasmLedger; falta tornar explícita a cadeia pai–filho.
6. **Invalidação do contexto derivado.** Cápsula de retomada, inventário de unidades e
   sugestão de próximo endereço levam hashes da missão, mapa, imagem e política que os
   geraram. Se um deles muda, reconstruir a projeção antes de selecionar uma ação. O
   [context drift gate do GSD Core](https://github.com/open-gsd/gsd-core/blob/87aca70344e61ea3c0af026e6076c2ad7d14d893/docs/features/context-drift-gate.md)
   usa tempos de commit/arquivo; no VeriMission, hashes e revisão canônica são mais precisos.
7. **Separar revisões concorrenciais de frescor semântico.** O `review()`/`start()` atual da 8.5
   exige que `review.revision == state.revision`; qualquer escrita posterior invalida G1.
   Reservas e recibos por wake elevarão essa revisão constantemente. Usá-la para invalidar
   o parecer do auditor causaria reprovação infinita mesmo sem mudança do candidato.
   `state.revision` serve ao compare-and-set; parecer liga-se a `mission_hash`, revisão do
   contrato, digest do candidato, critérios e evidências relevantes. Wakes em outra unidade
   não invalidam o parecer. G1 legado continua intacto em missões sem a política 8.6;
   no modo novo, a revisão de tópico é feita ao abrir o ciclo e sua relevância é rechecada
   dentro da wake sem consumir a wake inteira.

## Leitura fonte por fonte

| Fonte | Mecanismo confirmado no trecho inspecionado | Decisão de adaptação e limite |
| --- | --- | --- |
| [VeriHarness](https://github.com/SKZL-AI/veriharness/blob/047f966676a8734998c4802d14b4685b66a50f0e/src/hoh/evidenceclaim.py) | `EvidenceClaim` associa sujeito, candidato, spec/política, frescor e referência de execução; arquivo existente sozinho não verifica claim. A [arena QA](https://github.com/SKZL-AI/veriharness/blob/047f966676a8734998c4802d14b4685b66a50f0e/tests/test_qa_arena_readonly.py) testa selo e violação. | Claim específica por faixa e candidato; revisão de snapshot. A arena baseada em bits Unix não prova isolamento portável no Windows. |
| [LongHorizon-Harness](https://github.com/AMAP-ML/LongHorizon-Harness/blob/04d77b24e6d339efa2f96bf6d081c5b6089ed0c6/src/lh_harness/manager.py) | Manager roteia executor e auditor; relatório sem confirmação explícita permanece incompleto; crash/cancelamento tem saída própria. O `human_hook` pode parar ou estender o run. | Separar papéis e estados. Não usar o hook como espera geral nem importar a stack de provider/GUI. |
| [Graph Engineering](https://github.com/poweredbyGEN/graph-engineering/blob/42b36761b7460cbfa98b453494c35e98785fcc41/loops/evidence_loop/loop.py) | Check externo por argv, fingerprint de falhas e saída antecipada após erro idêntico; binário de check ausente falha alto. | Parar a tentativa repetitiva, gerar outra abordagem/unidade; a missão e as wakes continuam. O hash do erro sozinho não comprova mudança técnica. |
| [Completely](https://github.com/23ag1/completely/blob/be0dd058891a573d02ea8f3ec75c7f4bf7e2391a/plugin/agents/evaluator.md) | Avaliador default-FAIL exige caminho real, controle negativo, diff e inspeção de código; proíbe aprovação por teste vacuoso. | Gate por critério e prova do entrypoint real. A descrição read-only com ferramenta Bash é instrução, não isolamento forte. |
| [Citadel](https://github.com/SethGammon/Citadel/blob/3c317a0bf13f147efaa695db7c24117349119d07/docs/OPERATION_RECOVERY.md) | Journal com `pending/completed/unknown`, classe de efeito, ID de idempotência e recibo; assinatura só identifica alguém quando a chave confiável é fornecida separadamente. | Incorporar a semântica no estado/recibos existentes. Assinatura de parecer pode ser perfil opcional futuro; não aceitar chave fornecida apenas pelo próprio parecer como identidade confiável. |
| [GSD Core](https://github.com/open-gsd/gsd-core/blob/87aca70344e61ea3c0af026e6076c2ad7d14d893/docs/explanation/context-engineering.md) | Contexto renovado por tarefa, artefatos duráveis e verificação de deriva; [análise de dependências](https://github.com/open-gsd/gsd-core/blob/87aca70344e61ea3c0af026e6076c2ad7d14d893/docs/features/phase-dependency-analysis.md) cobre sobreposição de arquivos e fluxo produtor–consumidor. | Contexto de wake curto derivado do store e dependências explícitas entre VeriMission e Decompile. Não impor subagentes ou fases de conversa às wakes. |
| [GSD-2](https://github.com/gsd-build/gsd-2) | Repositório arquivado, citado pelo comparativo por estado persistente e automação. | Usar apenas como referência histórica; não duplicar seu store no VeriMission. |
| [Prime Agent](https://github.com/PrimeIntellect-ai/prime-agent/blob/04c031cc2f4178bf41842f3635ca6b644316f4b6/skills/rlm-review-evidence/SKILL.md) | Separa bytes carregados no REPL, fatias emitidas e varredura efetiva. Outras skills dependem do host para heartbeat/goal. | Escopo de leitura por claim. Aprendizado operacional versionado fica posterior, sem autoedição do aceite. |
| [Auto-RE-Agent](https://github.com/Vandermoore/auto-re-agent/blob/afefaa1659f7b271d228ff1cb6abae80cbdbaa97/src/re_agent/backend/protocol.py) | Capacidades explícitas de backend; [paridade](https://github.com/Vandermoore/auto-re-agent/blob/afefaa1659f7b271d228ff1cb6abae80cbdbaa97/src/re_agent/parity/engine.py) em sinais e achados; grafo JSON persistente. | Adaptador de domínio, diagnósticos sem score promocional e grafo regenerável. O grafo observado ignora certos erros de parse; não torná-lo autoridade canônica. |
| [REA](https://github.com/morluto/rea/blob/7a22ed85680037153832a72825d93ef92f6b43cc/.agents/skills/reverse-engineer-anything/SKILL.md) | Roteia por artefato e capacidade realmente anunciada; distingue registro da skill, servidor conectado e engine disponível; usa evidência retida e erros de recuperação. | Resolver falha pela camada certa; não interpretar setup ou timeout do cliente como decode concluído. Preservar resultado parcial e limites de entrega. |
| [Beads](https://github.com/gastownhall/beads/blob/fe6d3ca86ee1e9094861287a89946509d819f38d/issueops/readyclaimer.go) | `ready --claim` une seleção e compare-and-set; lease permite recuperar unidade cujo executor sumiu. [Gates assíncronos](https://github.com/gastownhall/beads/blob/fe6d3ca86ee1e9094861287a89946509d819f38d/plugins/beads/skills/beads/resources/ASYNC_GATES.md) bloqueiam apenas o item nomeado; gate humano não se autoaprova por timeout. | Reserva atômica, recuperação após reconciliação e pendência humana vinculada ao ato. O arquivo de [contrato de revisão esperada](https://github.com/gastownhall/beads/blob/fe6d3ca86ee1e9094861287a89946509d819f38d/backend/conformance/expected_revision_contract.go) explicita que sua suite é especificação com hooks ainda não conectados; não citá-la como implementação entregue. |
| [Speedrunlab](https://github.com/Speedrunlab/reverse-engineer-anything/blob/315d033c94acb08cf2155a7cf08144c138f15136/SKILL.md) | Rota pelo conteúdo, preserva origem de camadas extraídas, distingue observação/inferência/desconhecido e delimita negativas. | Cadeia pai–filho e escopo por afirmação. Seu gate inicial de aprovação e parada de análise não deve virar bloqueio global da missão VeriMission já autorizada. |
| [Anthropic CWC](https://github.com/anthropics/cwc-long-running-agents/blob/ad107a974bced5244f74dd283dbf2bfd3baee3a1/README.md) | Exemplos de default-FAIL, evaluator em contexto novo e handoff. O [hook de leitura](https://github.com/anthropics/cwc-long-running-agents/blob/ad107a974bced5244f74dd283dbf2bfd3baee3a1/claude-code-config/.claude/hooks/verify-gate.sh) declara explicitamente que qualquer arquivo lido libera qualquer critério e que Bash contorna o hook. | Usar como padrão conceitual; o gate real fica no CLI e exige evidência correspondente ao critério. |

Os catálogos [Awesome Agent Harness](https://github.com/Picrew/awesome-agent-harness),
[survey](https://github.com/shyringo/awesome-agent-harness-rv),
[Awesome Harness Engineering](https://github.com/walkinglabs/awesome-harness-engineering) e
[Awesome REA](https://github.com/yibie/awesome-rea) ajudam a selecionar referências e cenários
de avaliação; não são mecanismos executáveis para integrar por si só.

## Contrato adicional de aceite

| Cenário | Resultado exigido |
| --- | --- |
| Duas wakes escolhem ao mesmo tempo a única faixa pronta. | Uma reserva válida ganha; a outra escolhe outra unidade/pré-requisito ou reconsulta. A faixa não é executada em duplicidade. |
| Host expira depois de iniciar decode; backend termina e grava saída. | `unknown` persiste, a saída é reconciliada e vinculada ou rejeitada; nenhuma repetição cega da mesma ação. Outras faixas prontas continuam. |
| Ferramenta ausente, timeout do backend e falha de decode no alvo. | Códigos e próxima ação são distintos: reparar/adaptar, ajustar recurso ou mudar hipótese/faixa. Nenhum vira “teto” nem sucesso. |
| Cápsula de wake foi gerada antes da mudança de mapa ou missão. | Não seleciona ação pela cápsula antiga; recompõe o contexto a partir do store e do alvo atuais. |
| Parecer do candidato A está pendente; wakes B e C escrevem no estado. | A revisão concorrencial avança, mas o parecer de A continua válido se candidato, contrato, critério e evidências de A não mudaram. |
| Firmware contém imagem filha; claim cita função da filha. | A observação traz cadeia de hashes/offsets/receita até a imagem original; endereço da filha não é tratado como offset do pai. |
| Amostra de 20 de 100 funções não revela chamada indireta. | Claim negativo é limitado às 20 inspecionadas; total restante e método de varredura são explícitos. |
| Replay de cenários 8.5 e 8.6. | Relatar wakes com operação nuclear pronta/executada, pré-requisitos executados, duplicações, retries cegos, falsos `verified`, operações `unknown` e custo. Nenhuma métrica isolada substitui a inspeção dos recibos. |

Esses critérios complementam o plano, mantendo a regra decisiva: uma pendência humana em uma
unidade não retira as demais da fila de trabalho. O único bloqueio local é a ação cujo escopo
realmente exige decisão; uma wake com trabalho autorizado executa a operação principal ou um
pré-requisito material para ela.
