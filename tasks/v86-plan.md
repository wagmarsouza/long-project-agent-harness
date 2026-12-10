# Plano de aprimoramento — VeriMission Control 8.6

Estado: plano de origem, 10/12/2026. A implementação da preview 8.6 incorpora
`wake_policy`, seleção e execução de ações físicas, recibos duráveis, isolamento local
de decisões humanas e `audit_policy` opt-in com bundle de candidato e gate de fechamento.
As seções abaixo preservam o escopo estudado; capacidades não citadas na nota de release
continuam como investigação, sem alegação de implementação.
Base local examinada: `main` em `598eccc74425e76ec1c496352b740a8dd021cd71`.
Rastreamento de implementação: [v86-todo.md](v86-todo.md).
Plano complementar da skill de domínio: [v86-disasmledger-plan.md](v86-disasmledger-plan.md).
Auditoria aprofundada das fontes concorrentes: [v86-competitive-audit.md](v86-competitive-audit.md).

**Decisão central:** a primeira entrega funcional da 8.6 será o ciclo executável de wakes:
selecionar unidade pronta, executar a operação principal, registrar observação e continuar.
Sem unidade pronta, executar um pré-requisito técnico. Revisões e decisões humanas ficam em
uma trilha paralela. Auditoria, evidência vinculada e testes discriminantes entram em seguida
para qualificar o que foi feito, sem transformar o parecer pendente em espera da missão.

## 1. Evidência utilizada e limite do estudo

O anexo do usuário, `Texto colado.txt`, é uma análise comparativa de 1.447 linhas; não contém os
pacotes das skills citadas. Sua seção 15 declara que não houve auditoria integral dos códigos nem
execução dos testes externos. Para este plano foram lidos trechos concretos de código, testes e
skills dos projetos abaixo, em commits fixados. Isto valida os mecanismos **nesses trechos**, mas
não é um benchmark nem uma auditoria integral de cada projeto.

| Referência e commit | Evidência examinada | Lição para a 8.6 |
| --- | --- | --- |
| [VeriHarness](https://github.com/SKZL-AI/veriharness/tree/047f966676a8734998c4802d14b4685b66a50f0e) `047f966` | `src/hoh/evidence.py`, `evidenceclaim.py`, `orchestrator.py`, `tests/test_qa_arena_readonly.py`, `test_route_receipts.py` | Claims precisam de sujeito, candidato, política e referências de execução; auditoria deve observar uma cópia congelada e rejeitar deriva. |
| [Graph Engineering](https://github.com/poweredbyGEN/graph-engineering/tree/42b36761b7460cbfa98b453494c35e98785fcc41) `42b3676` | `loops/evidence_loop/loop.py`, `src/graph_engineering/worktrees.py` | Saída determinística de checks, fingerprint de falhas repetidas e isolamento são úteis, mas worktrees exigem módulo próprio e testes multiplataforma. |
| [LongHorizon-Harness](https://github.com/AMAP-ML/LongHorizon-Harness/tree/04d77b24e6d339efa2f96bf6d081c5b6089ed0c6) `04d77b2` | `src/lh_harness/manager.py`, `auditor_agent.py`, árvore `supervisor/` | Separar manager, executor e auditor; cabeçalho/estado de auditoria incompleto não autoriza conclusão. Orquestração integral fica fora do núcleo 8.6. |
| [Completely](https://github.com/23ag1/completely/tree/be0dd058891a573d02ea8f3ec75c7f4bf7e2391a) `be0dd05` | `plugin/hooks/guard-close.sh`, `quality-gate.sh` | Gates em hooks podem impor regras em um host específico; o gate essencial da 8.6 precisa residir no próprio executor. |
| [Prime Agent](https://github.com/PrimeIntellect-ai/prime-agent/tree/04c031cc2f4178bf41842f3635ca6b644316f4b6) `04c031c` | `skills/rlm-heartbeat/SKILL.md`, `rlm-review-evidence/SKILL.md`, `goal/SKILL.md` | Distinguir dados carregados, fatias vistas e varredura programática; heartbeat e goal são APIs do host, não capacidades portáveis do VeriMission. Licença do repositório não foi confirmada para transplante de código. |
| [Auto-RE-Agent](https://github.com/Vandermoore/auto-re-agent/tree/afefaa1659f7b271d228ff1cb6abae80cbdbaa97) `afefaa1` | `src/re_agent/utils/evidence.py`, `tests/test_audit_regressions.py` | Gates de compilação/runtime e backends RE são específicos do DisasmLedger; não entram no núcleo genérico. |

Não copiar código externo nesta etapa. Antes de qualquer incorporação literal, confirmar licença,
dependências, compatibilidade e atribuição por arquivo. Na implementação, reproduzir o princípio
com design próprio e testes locais.

## 2. Diagnóstico da v8.5 atual

| Controle | Estado local observado | Lacuna material |
| --- | --- | --- |
| Check executado, argv sem shell, status e identidade de artefato | Implementado em `scripts/harness.py` e no fluxo 8.3. | Não comprova que o teste discrimina a falha visada. |
| Preservação por obrigação/caso e hashes de entrada, ferramenta, contexto e resultado fresco | Implementado, opt-in, em `v83_regression.py`; `close` aplica a política adotada. | O mesmo executor pode produzir e interpretar parte da prova; hashes não autenticam o autor nem o sentido da execução. |
| Controles negativos e mutações | Campanhas finitas e sintéticas de assurance; orientação no `SKILL.md`. | Não há contrato geral de red-before/green-after nem negativo por critério de missão. |
| Evidência vinculada a afirmações | Regra textual 42 da 8.5; claims e relatórios existentes. | Falta esquema verificável de cadeia por afirmação que bloqueie promoção sem vínculo suficiente. |
| Auditor independente | Recomendação de revisão; não há papel obrigatório com recibo separado para fechamento. | Falta um veredito externo sobre o candidato exato, com achados bloqueantes e tratamento de ausência/inconclusão. |
| Continuidade e step-back | Regras 38–45 e gate de orçamento/estagnação já existentes. | Falta fazer da hipótese de “teto” uma unidade operacional de desbloqueio e comprovar que cada wake avançou na trilha principal, sem esperar por uma decisão humana pendente. |
| Host hooks, schedules, múltiplos agentes e worktrees | Não são capacidades do núcleo. | Não atribuir ao produto uma automação que depende do host nem torná-la pré-requisito universal. |

O código executável empacotado na 8.5 é a continuidade do motor 8.4; a novidade 8.5 foi sobretudo
governança em `SKILL.md` e `references/v85-continuity.md`. A 8.6 deve produzir uma diferença
observável no motor e nos testes, sem substituir o store YAML canônico.

## 3. Objetivo e contrato da 8.6

**Objetivo:** impedir que uma entrega relevante seja fechada como `verified` quando faltem prova
fresca, revisão independente requerida ou uma conclusão específica por critério; transformar
repetição de falhas e alegações de “teto” em trabalho concreto de desbloqueio. Enquanto houver
orçamento e ação autorizada, as wakes continuam avançando a **trilha principal da missão**;
pendências humanas correm em paralelo e não a colocam em espera. A decisão do motor deve ser
reproduzível a partir da missão, do candidato e dos recibos registrados.

**Compatibilidade e autoridade:** missões preexistentes sem política nova mantêm semântica legada.
Uma missão existente só adota ou altera a política por `preview-mission`/`revise-mission` e
autorização humana específica. Isso não inicia enquete, pergunta recorrente ou pausa de wakes:
a proposta fica registrada como pendência paralela e o plano principal continua executando o
contrato já autorizado. Novas missões podem adotar a política desde `init`. Nenhuma ferramenta
do host é interceptada automaticamente. O estado de verdade segue em `.harness/state.yaml`;
bundles e relatórios são projeções ou evidência imutável referenciada por hash.

**Modelo de confiança:** um hash prova identidade dos bytes observados, não honestidade do
executor, identidade humana ou cognição do revisor. Uma revisão independente exige ator/sessão
distintos e um pacote do candidato congelado; isso é separação operacional verificável apenas
até o limite das credenciais/atestados que o host disponibiliza. Sem atestado confiável, declarar
`separação não autenticada` e não prometer independência criptográfica. Fornecer ao reviewer
um bundle/cópia congelada e limitar suas ferramentas quando o host permitir. Um prompt que
proíbe escrita não constitui isolamento; comparar hashes ao final também não prova ausência
de escrita transitória. O recibo declara o nível de isolamento efetivo. Achados críticos/altos
ficam abertos até resolução ou decisão humana explícita, preservando o histórico; uma pendência
de revisão não suspende trabalho autorizado
nas demais unidades da missão.

### Decisões de escopo

1. **Avaliação `fail-closed` por critério adotado.** Estados `pass`, `fail`, `missing`, `skipped`,
   `timeout`, `stale`, `inconclusive` e `not-applicable` são distintos. Só `pass` atual satisfaz
   critério obrigatório; ausência de prova nunca vira aprovação por default. Isto estende o
   comparador existente em vez de reescrever o motor de preservação.
2. **Bundle e parecer independentes.** Adicionar um contrato versionado de revisão, com IDs de
   missão/revisão/ciclo/critério, digest do candidato (incluindo árvore suja com manifesto),
   contexto/check/política, recibos vinculados, ator/sessão, escopo visto e achados. A revisão
   é importada e validada pelo executor; `close verified` recusa ausência, autocertificação,
   divergência de candidato, deriva de artefato ou achado bloqueante quando a política requer
   auditor. Human reviewer e adapter de agente externo usam o mesmo contrato.
   Separar `state.revision`, usada para compare-and-set de wakes, da revisão semântica da
   missão e do digest do candidato. Escritas em outras unidades não invalidam o parecer.
3. **Teste discriminante por tipo de trabalho.** Correção de bug com reprodução disponível:
   registrar red-before no baseline e green-after no candidato; se não houver reprodução
   viável, registrar exceção motivada aprovada na missão. Funcionalidade nova ou pesquisa não
   exige falha anterior artificial; exige teste/checagem que distingua um resultado errado.
   Um controle negativo conhecido ou mutação isolada fica obrigatório apenas para critérios
   críticos marcados na política. Infraestrutura falha e mutante sobrevivente não contam.
4. **Antiteto executável e continuidade.** Fingerprint normalizado de falhas repetidas e da
   abordagem aciona `step-back-required` depois de limiar explícito; não é estado terminal.
   A alegação de “teto” vira uma unidade filha de desbloqueio ligada ao objetivo original,
   com obstáculo específico, evidência limitada, alternativas já tentadas e próxima ação
   verificável. Ela não altera objetivo, critérios ou orçamento da missão. Cada wake seleciona
   trabalho da trilha principal. Em desassemblagem, havendo trecho decodificável, a wake
   **executa decodificação**; não troca isso por relato de status, espera de parecer ou apenas
   planejamento. Quando nenhum trecho estiver pronto, executa um pré-requisito que habilite
   nova decodificação: resolver jump table, recuperar layout de struct, reconhecer idiom ou
   melhorar ferramenta. Em qualquer outra missão, aplica-se a mesma prioridade à operação
   nuclear verificável daquele domínio; se ela estiver bloqueada, executa-se um pré-requisito
   concreto que a viabilize. O relatório
   registra unidade atacada, operação executada, evidência e próximo passo. A próxima tentativa
   após repetição precisa mudar hipótese, representação, ferramenta, decomposição ou unidade;
   renomear a mesma abordagem não satisfaz o gate.
5. **Decisões humanas fora do caminho crítico das wakes.** Uma aprovação necessária para
   revisar a missão, mudar oracle, liberar publicação ou fechar um candidato específico fica
   registrada como pendência paralela. O motor não reapresenta a pergunta a cada wake, não
   usa silêncio como consentimento e não põe a missão inteira em `waiting`. A próxima wake
   prossegue com o contrato atual em unidades abertas, executando a operação nuclear da
   missão — decodificar, quando se trata de desassemblagem — ou um pré-requisito necessário
   para retomá-la. Se o parecer independente requerido não chegou, o candidato não fecha
   como `verified`, mas as outras unidades autorizadas continuam em execução. Somente pausa/cancelamento
   explícito do usuário, orçamento declarado esgotado ou impossibilidade demonstrada de toda
   ação autorizada admitem parada; essa impossibilidade exige inventário de unidades e
   alternativas tentadas, sem rótulo de “teto”. Nenhum loop ou schedule novo é criado.
6. **Gate portável no CLI.** Uma avaliação de fechamento somente de leitura exibe motivos de
   recusa antes de `close`. Hooks de host, se adicionados no futuro, apenas chamam esse gate;
   não contêm lógica de autoridade e não são requisito para operar.

### Extração dos projetos concorrentes, com fronteira de adoção

| Projeto e código observado | Extrair para o VeriMission 8.6 | Extrair para o DisasmLedger | Não transplantar / limite |
| --- | --- | --- | --- |
| VeriHarness: `evidenceclaim.py`, `evidence.py`, teste da arena QA | Claim com sujeito, candidato, revisão, política, frescor e referência de execução; revisão de candidato congelado. | Vincular afirmação sobre função/estrutura aos bytes e decode efetivamente inspecionados. | Arena Linux com bits de escrita não é prova portátil de isolamento no Windows; hash não autentica revisor. |
| Completely: `evaluator.md`, `guard-close.sh`, `quality-gate.sh` | Critérios começam não comprovados; evaluator independente verifica caminho real, diff e controle negativo; gate de fechamento no CLI. | Testar o caminho real de `decode-run` e `qualification.py`, não apenas relatório sintético. | Hooks Claude/Beads não são mecanismo universal; `quality-gate.sh` informa falhas mas não bloqueia cada edição. |
| Graph Engineering: `loops/evidence_loop/loop.py` | Fingerprint de falhas e orçamento finito; falha igual exige mudança de método, nunca encerramento por “teto”. | Seleção de outro endereço ou pré-requisito quando decode repete falha. | O loop externo pode parar cedo; no VeriMission, parar uma tentativa não suspende a missão ou suas wakes. |
| Graph Engineering: `worktrees.py`, `tests/test_worktrees.py` | Somente contrato de candidato/manifesto para trabalho isolado futuro. | Possível cópia de trabalho para mutações e candidatos, após prova de portabilidade. | Implementação usa `fcntl`; não transplantar para o núcleo Windows. |
| LongHorizon-Harness: `manager.py`, `auditor_agent.py`, `supervisor/lifecycle.py` | Separar planejamento, execução e parecer; estados incompletos/crashes não viram conclusão. | Fornecer ações e observações de domínio, sem controlar a missão. | Não introduzir stack de provider, GUI e supervisor como dependência da skill. |
| Prime Agent: `rlm-review-evidence/SKILL.md`, `rlm-heartbeat/SKILL.md` | Distinguir dados carregados, trechos vistos e varredura executada; continuar em host wake existente. | Delimitar bytes/faixas decodificados e universo não visto. | Heartbeat RLM é API própria do host; licença do repo não foi confirmada para copiar código. |
| Auto-RE-Agent: `backend/protocol.py`, `backend/exports.py`, `parity/engine.py`, `core/knowledge_graph.py` | Aceitar evidência neutra, sem tornar RE requisito geral. | Interface de capacidades de backend, export congelado, diagnósticos de paridade e grafo derivado. | Paridade/score estrutural não promove sem os gates D‑a…D‑f; grafo paralelo não vira ledger canônico. |

O comparativo também cita Citadel, GSD Core, Beads, REA e Reverse Engineer Anything.
Uma segunda leitura de seus repositórios públicos sustenta estas **linhas de investigação**,
sem tratá-las como código já auditado ou dependência da 8.6:

| Fonte adicional | Princípio útil | Decisão para a 8.6/5.0 |
| --- | --- | --- |
| [Citadel](https://github.com/SethGammon/Citadel) | Eventos de ciclo de vida e recibos integrados ao host. | Definir eventos opcionais de entrada/saída de wake; o CLI conserva a regra de autoridade, mesmo sem hook. Não introduzir `Needs You` como parada global. |
| [GSD Core](https://github.com/open-gsd/gsd-core) | Contexto curto por fase com progresso persistente. | Gerar um contexto de retomada a partir do estado canônico: missão, unidade, hipótese atual, evidências e próxima ação. O resumo não decide conclusão. |
| [Beads](https://github.com/gastownhall/beads) | Grafo de dependências e cálculo de unidades prontas. | Implementar `ready`/`needs_prerequisite` no YAML existente, com detecção de ciclos e ordem justa; não trocar o store por Dolt. Uma pendência humana é uma dependência local, não da missão inteira. |
| [REA](https://github.com/morluto/rea) e [Reverse Engineer Anything](https://github.com/Speedrunlab/reverse-engineer-anything) | Escolha da ferramenta segundo artefato e capacidade. | Testar no Decompile um adaptador de backend e detecção do tipo de alvo, com saída congelada e proveniência. Não prometer suporte a ferramentas sem adaptador testado. |

Na implementação, verificar arquivos, licenças, casos adversariais e custo de integração dessas
fontes antes de atribuir-lhes mecanismos específicos. A lista do anexo é uma hipótese de desenho,
não uma ordem de implementação nem prova de que os 15 mecanismos estão prontos para transplante.

A análise anexada atribui red-before/green-after ao VeriHarness e sabotagem/mutação ao Graph
Engineering. Nos arquivos prioritários examinados não foi confirmada uma implementação geral
dessas duas políticas nesses projetos. Tratá-las como **propostas de desenho** para a 8.6,
apoiadas também no evaluator do Completely e na assurance sintética já existente, e confirmar
origem/alcance antes de citar qualquer uma como capacidade herdada. Não copiar código externo.

### Destino dos 15 mecanismos do comparativo

| Itens do anexo | Destino proposto | Motivo e ordem |
| --- | --- | --- |
| 9, 10 (estagnação, heartbeat) | 8.6 F1: fingerprint, retomada e recibo por wake; agendamento fica no host. | Resolver a repetição e a wake vazia antes de sofisticar o fechamento. Recuperação de execução desconhecida não é retry cego. |
| 6 (manager–executor–auditor) | 8.6 F0–F3: responsabilidades e contratos separados. | Separação lógica primeiro; despacho automático de múltiplos agentes depois. |
| 3, 5 (default-fail, hash) | 8.6 F2: avaliação por critério e bundle do candidato. | `missing`/`stale` recusam promoção; hash identifica bytes e revisão, não autor. |
| 1 (auditor independente) | 8.6 F3: parecer importado do candidato congelado. | Pendência trava só `close verified` daquele candidato; execução autorizada segue. |
| 2, 4 (red/green, mutação) | 8.6 F4: discriminantes proporcionais ao critério. | Bug com reprodução exige baseline vermelho; pesquisa/feature usa outro teste discriminante, sem falha artificial. |
| 7 (hooks) | Adaptadores opcionais após o gate portável do CLI. | Hook específico de host não pode ser a única fonte de verdade nem criar espera global. |
| 8 (worktrees) | Extensão posterior com identidade de candidato, concorrência e testes Windows/Linux. | Isolamento precisa ser real; a implementação observada não é portável por simples cópia. |
| 11 (aprendizado com rollback) | Experimento posterior de heurísticas versionadas. | Estratégia pode evoluir; missão, aceite e política não se autoalteram. |
| 12–15 (P-code/CFG, paridade, backend, grafo) | Decompile D02/D07 e extensões de domínio. | Diagnóstico estrutural informa investigação; não substitui decode físico nem D‑a…D‑f. |

O anexo dá prioridade maior a auditoria; aqui a ordem muda por causa da exigência operacional
do usuário. Sem execução nuclear por wake, um parecer excelente pode apenas certificar uma
missão parada. Os gates de evidência continuam obrigatórios para a conclusão aplicável.

### Protocolo antiteto: de regra textual a contrato executável

**Invariante de continuidade.** Para toda wake efetivamente entregue pelo host, se a missão
tem aceitação pendente, orçamento disponível e ao menos uma ação autorizada, o resultado da
wake contém uma **operação nuclear executada** numa unidade aberta. Se nenhuma operação nuclear
estiver pronta, contém a **execução de um pré-requisito** que a torne mais viável. Em desassemblagem,
operação nuclear é decodificar bytes/instruções de faixa identificada; em outro domínio a missão
ou o adaptador declara a operação observável equivalente. Um texto “continuarei”, um plano
repetido, um check de agenda ou uma pergunta ao usuário não satisfaz a invariante.

1. **Entrada e recuperação.** Ao iniciar a wake, validar missão/revisão, orçamento, último ciclo,
   candidato e recibos. Uma tentativa `pending` sem resultado vira `unknown` até reconciliação;
   distinguir timeout do host, timeout da ferramenta, falha do alvo e limpeza incompleta.
   Classificar o efeito como puro, reversível, externo idempotente ou externo não repetível
   antes da execução. Só repetir quando a classe e a reconciliação o permitirem. O estado
   incerto dessa unidade não suspende outras unidades prontas. Pendências humanas são
   contexto paralelo, nunca estado global `waiting`.
2. **Inventário de trabalho.** Manter unidades físicas/objetivos abertos com identidade estável,
   dependências e três classes operacionais: `ready` para operação nuclear, `needs_prerequisite`
   para bloqueio técnico reduzível e `external_dependency` para dependência externa específica.
   A classificação é reavaliada em cada wake com evidência atual. Unidade sob parecer continua
   aberta, mas não impede as demais. Se o universo for desconhecido, declarar cobertura
   indeterminada e buscar inventário; não afirmar que o trabalho acabou.
3. **Seleção e reserva antes de qualquer espera.** Primeiro escolher uma unidade `ready` e executar a
   operação nuclear. A ordem é estável e documentada (por exemplo, maior dependência desbloqueada,
   depois ID), com registro dos IDs não escolhidos para evitar fome permanente. Sem `ready`,
   escolher o pré-requisito mais concreto de uma unidade aberta. Se o bloqueio envolver uma
   decisão humana, trabalhar nas demais unidades `ready`/`needs_prerequisite`; a pergunta não
   ocupa uma wake. Se pareceres estiverem pendentes, preparar mais evidência e continuar o
   trabalho técnico autorizado em outras unidades. `wake-plan` é prévia; `wake-claim` revalida
   estado e reserva uma unidade sob o lock YAML existente, com revisão esperada, ID da wake e
   chave de idempotência. O lock é liberado antes da operação. Outra wake não toma a mesma
   unidade; reserva expirada exige reconciliação, não redispatch automático.
   O G1 legado da 8.5 permanece para missões antigas; no fluxo 8.6, a revisão de tópico
   ocorre na abertura do ciclo e sua relevância é revalidada dentro da wake, sem trocar
   a operação nuclear por uma wake dedicada apenas à revisão.
4. **Conversão do “teto”.** Qualquer enunciado que use dificuldade, retorno decrescente, taxa
   baixa de promoção, “tudo pronto”, “sem saída” ou sinônimo para encerrar a missão é recusado
   como estado. Registrá-lo apenas como hipótese limitada ao **método atual** e criar, sob a
   missão original, uma unidade filha de desbloqueio: `{parent_unit, blocker, observed_evidence,
   attempted_methods, next_distinct_action, expected_observation, budget_slice}`. Não é nova
   missão, não muda aceite, não ganha contagem de progresso e não pede aprovação para existir
   se a ação já estiver no escopo autorizado. Detector de frases só sinaliza para revisão;
   o gate real depende de estados e recibos estruturados, pois sinônimos são ilimitados.
5. **Escada de mudança de método.** Após falhas idênticas ou ausência de avanço no limiar
   contratado, comparar fingerprint de alvo, entrada, ferramenta, hipótese e falha. Exigir
   diferença técnica demonstrável: reler referência com questão nova, mudar representação,
   decompor unidade, melhorar ferramenta, mudar unidade/pré-requisito ou mudar método.
   Uma repetição com nome novo, mesmos inputs e mesmo erro é recusada como `blind_retry`.
   A recusa produz seleção de alternativa na wake seguinte, não pausa do programa.
6. **Recibo da wake.** Registrar alvo, operação planejada, comando/ator autorizado, insumos
   e seus hashes, transição `pending → completed|failed|unknown`, execução real,
   saída/artefato, duração, classe de efeito, falha tipada,
   efeito sobre dependências, próxima ação e motivo de seleção. Tentativa falha conta como
   tentativa executada, **não** como progresso ou descoberta. Recibo sem execução não satisfaz
   continuidade; hipótese nova sem ação só prepara a próxima wake e não pode repetir-se.
7. **Restrições legítimas.** Pausa/cancelamento explícito, orçamento declarado esgotado e
   ausência demonstrada de toda ação autorizada são tratados com seus próprios estados.
   Para alegar ausência de ação, enumerar unidades, bloqueadores externos, degraus de
   step-back tentados e por que nenhum pré-requisito pode ser executado no escopo atual.
   Não inventar trabalho, estender orçamento, revisar missão ou usar silêncio como aprovação.
   Uma decisão humana pendente sobre uma unidade nunca satisfaz essa prova se outra unidade
   ou pré-requisito está disponível.
8. **Fronteira do host.** O executor pode garantir a seleção e validar recibos das wakes que
   recebe; não pode prometer que o host as agendou. Definir `wake-plan` (prévia somente leitura),
   `wake-claim` (reserva atômica) e `wake-record` (resultado vinculado à reserva) para o
   scheduler já autorizado. Cápsulas de retomada são projeções: hash/revisão da missão,
   candidato, mapa e política invalidam uma cápsula antiga antes da seleção. Um piloto
   com host simulado deve provar várias wakes consecutivas, interrupção/retomada e decisão
   humana pendente sem no-op. Não criar serviço/cron/heartbeat implicitamente.

**Critério antiteto de release:** em um cenário sintético com dez unidades, parecer pendente
em uma e pelo menos três unidades decodificáveis, três wakes consecutivas devem executar três
operações de decodificação em unidades identificadas; nenhuma
faz polling da decisão. Em cenário sem unidade pronta, a wake executa pré-requisito e a
seguinte tenta a operação nuclear desbloqueada. Os mesmos cenários são repetidos com outra
operação de domínio para mostrar que a regra é genérica. O teste verifica recibos reais, não
apenas texto de plano.

## 4. Fases de implementação e critérios de aceite

### F0 — contrato e baseline (T01–T02)

- Congelar a revisão 8.5 e executar suítes locais 8.5/8.4, registrando contagens, skips e
  duração reais antes de modificar o motor. Ler os pontos de extensão `start/check/close`,
  preservação, medida, periodic review e importação de runs.
- Especificar esquemas `review_policy` e `review_receipt` com exemplos bons/ruins e tabela de
  compatibilidade. Provar que missão antiga sem política tem decisões e formato essenciais
  equivalentes; definir migração apenas opt-in. Especificar duas filas lógicas no mesmo store:
  ações da trilha principal e pendências de autoridade/revisão, sem scheduler separado.
  Congelar o contrato genérico `wake-plan`/`wake-claim`/`wake-record` com o adaptador de domínio
  `disasm-wake-action-v1`/`disasm-decode-observation-v1` do [plano Decompile 5.0](v86-disasmledger-plan.md).
- **Gate F0:** especificação revisada, tabela de ameaças/limites e baseline de testes guardados.
  Especificar dois eixos de revisão: `state.revision` concorrencial e identidade semântica
  missão/candidato/evidência, com fixtures mostrando que uma wake B não envelhece o parecer A.

### F1 — ciclo de wakes e desbloqueio (T08)

- Implementar seletor determinístico de unidade pronta, registro da execução e sua observação,
  reserva atômica sob o lock existente, reconciliação de tentativa interrompida, classes de
  efeito, falhas tipadas, fingerprint de falha e unidade filha de desbloqueio.
  Gerar contexto de retomada curto a partir do estado canônico. Separar pendência de autoridade
  da fila de execução, sem criar outra missão nem aguardar resposta humana. Arquivos previstos:
  módulo isolado `scripts/v86_wakes.py`, testes de ciclo/retomada e
  `references/v86-continuity.md`; `harness.py` continua entrada e o YAML permanece canônico.
- **Gate F1:** em três wakes consecutivas com faixas prontas, três operações de decode são
  efetivamente executadas e registradas, mesmo com parecer pendente; sem faixa pronta, há
  execução de pré-requisito. Um segundo domínio prova o mesmo contrato. Falha repetida muda
  método/unidade; não há wake vazia por “teto” ou aprovação pendente. O gate físico de decode
  usa D02–D04 da Decompile em trabalho coordenado; um mock do adaptador não o satisfaz.
  Duas wakes concorrentes não executam a mesma unidade; timeout do host não provoca retry
  cego nem suspende outras faixas prontas.

### F2 — veredito por critério e bundle imutável (T03–T04)

- Implementar avaliação pura que não execute comandos, não edite estado e recuse estados
  ausentes/ambíguos. Exportar bundle canônico do candidato com critérios, hashes e referência
  dos checks frescos; entradas e saídas separadas.
- **Gate F2:** mesmo candidato + mesmas provas geram mesma avaliação; alteração de um byte,
  contexto, política ou revisão invalida o bundle; `missing` e `skipped` não viram `pass`.

### F3 — auditoria e fechamento (T05–T06)

- Implementar importação/validação do parecer, registrar achados e integrar com `close`. Usar
  parecer sobre bundle congelado e checagem de deriva; declarar modo read-only somente quando
  imposto pela superfície efetiva de ferramentas/sistema. Impossibilidade de atestar identidade
  ou isolamento aparece como limite. Um reviewer não pode sanar o próprio achado com simples
  mudança de
  texto; correção exige novo candidato/check/parecer ou revisão humana autorizada. Parecer
  ausente bloqueia só o fechamento correspondente; a seleção da próxima wake continua.
- **Gate F3:** `close verified` recusa parecer ausente, do próprio executor, sobre outro digest,
  incompleto, contraditório, com achados bloqueantes ou emitido antes do check relevante.
  Escrita de recibo em unidade não relacionada não invalida parecer ainda atual.
  `blocked`/`interrupted` continuam registráveis com próximo passo.

### F4 — força dos testes (T07)

- Adotar red/green/controle negativo segundo a política e tipo de tarefa, reutilizando o
  comparador e assurance existentes sem confundir campanhas sintéticas com prova da missão.
- **Gate F4:** bug corrigido sem red-before exigido recusa fechamento; mutação que não é
  detectada ou falha de infraestrutura não qualifica. O teste cobre o caminho real usado
  pela operação, não somente parser, relatório ou mock.

### F5 — qualificação e entrega (T09–T10)

- Testar fixtures portáveis (Windows/Linux), falhas de processo, YAML parcial, corrida de
  alteração de arquivos, symlinks, candidatos Git sujos, revisões concorrentes, política
  ausente, claim concorrente, efeito incerto e fronteira de autorização. Repetir cenários
  equivalentes sobre 8.5/8.6 e relatar operação nuclear por wake, duplicação, retries cegos,
  falsos `verified` e custo. Testar a cópia `skills/skill-harness-v8-6` final, não
  só a árvore de desenvolvimento; checar paridade de recursos, versões e documentação.
- Rodar suite completa, assurance finita pertinente e CI real. Relatar executado x declarado.
  Preparar changelog, migração opcional, pacote e publicação somente após qualificação da
  implementação e autorização aplicável. **Gate F5:** nenhum teste crítico falha; resultados
  e limites ficam em recibo de release. Não anunciar v8.6 como lançada antes disso.

## 5. Matriz mínima de ensaios adversariais

| Caso | Resultado obrigatório |
| --- | --- |
| Bundle válido, check recente, reviewer distinto, nenhum achado | `verified` pode prosseguir se os demais gates legados passarem. |
| Check ausente, skip, timeout, resultado parcial ou contexto alterado | Fechamento verificado recusado com motivo por critério. |
| Parecer do próprio executor ou sem identificação separável | Recusa de independência requerida; sem falsa autenticação. |
| Parecer de outro candidato, política ou revisão; árvore suja sem manifesto | Recusa por identidade/deriva. |
| Reviewer altera e restaura arquivo durante auditoria | Detectar ao menos deriva observável; documentar que metadados/hashes locais não provam ausência absoluta de escrita. |
| Achado bloqueante reescrito como resolvido sem novo check | Recusa; histórico permanece. |
| Red-before ausente numa correção de bug sob política obrigatória | Recusa ou exceção explicitamente aprovada e registrada. |
| Controle negativo não falha como esperado ou ferramenta está ausente | Não qualifica discriminação. |
| Falha repetida; orçamento esgotado; pausa explícita | Estados separados: step-back, budget stop e pause, respectivamente. |
| Revisão humana pendente em uma unidade, outras unidades abertas | Próxima wake executa operação nuclear em outra unidade sob o contrato atual; decodifica trecho pronto em desassemblagem, ou executa o equivalente do domínio. Não repete pergunta nem entra em `waiting` global. |
| Parecer independente ausente para candidato A | `close verified` de A recusado; outra unidade autorizada continua em execução, inclusive decodificação quando aplicável. |
| Há unidade pronta e uma ação humana pendente | A wake executa a operação nuclear e registra evidência; a pendência humana não ocupa a wake. |
| Duas wakes concorrentes selecionam a mesma unidade | Reserva sob lock e revisão esperada atribui a unidade a uma wake; a outra reconsulta sem executar em duplicidade. |
| Host expira após iniciar ação | Tentativa permanece `unknown`; reconciliação antes de retry, com execução em outra unidade pronta durante a investigação. |
| Cápsula foi gerada antes de mudança do contrato ou mapa | Invalidar projeção, ler estado canônico e selecionar com dados atuais. |
| Parecer A foi emitido; wake B escreve em outra unidade | `state.revision` muda sem invalidar A quando contrato, candidato e prova de A são idênticos. |
| “Teto” declarado com aceitação não cumprida | Criar unidade filha de desbloqueio com obstáculo e ação verificável; a wake seguinte executa um degrau novo do step-back. |
| Todas as unidades parecem bloqueadas | Inventariar bloqueios, escolher uma ação de redução de bloqueador e registrar execução; parada somente se nenhuma ação autorizada for demonstravelmente possível. |
| Wake de “monitoramento”, reenvio da mesma pergunta ou relatório de status repetido | Não contar como progresso; agendar próxima ação concreta na trilha principal. |
| Missão 8.5 sem nova política | Mesma decisão de gates legados; nenhum reviewer exigido retroativamente. |

## 6. Itens conscientemente adiados

- **Orquestrador manager/executor/auditor completo, timers e recuperação de órfãos:**
  proposta para 8.7/9.0 após interface de auditoria estável. A v8.6 define o contrato e aceita
  parecer externo, mas não despacha agentes nem cria heartbeats. A seleção de trabalho no
  início de cada wake permanece obrigatória no contrato 8.6, usando o scheduler do host que
  já esteja autorizado e existente. A prioridade é a operação nuclear da missão, como
  decodificação de trecho pronto, antes de trabalho auxiliar que não a habilite diretamente.
- **Worktrees paralelas e merge de candidatos:** módulo opcional futuro; exige prova de isolamento,
  portabilidade Windows, gestão de conflitos e identidade do tree aplicado. Não basta adicionar
  `git worktree add` ao fluxo atual.
- **Aprendizado persistente/rollback de heurísticas:** experimentar como dados versionados e
  avaliados, sem permitir autoedição de critérios, política ou missão.
- **P-code, CFG, paridade binária, múltiplos backends RE e grafo de funções:** não entram no
  núcleo genérico. O [plano Decompile 5.0](v86-disasmledger-plan.md) inclui interface de backend,
  diagnóstico estrutural/paridade e grafo derivado em etapas opcionais, sempre subordinados
  aos gates D‑a…D‑f e à evidência física de decode.
- **Hooks Claude específicos e RLM heartbeat:** adaptadores opcionais por host, condicionados
  às permissões e APIs reais. Uma skill instalada não cria agenda nem autorização.

## 7. Ordem, dependências e estimativa

`T01 → T02 → T08 → T03 → T04 → T05 → T06`; `T03 → T07`;
`T06 + T07 + T08 → T09 → T10`.
Na trilha conjunta, `T02 → D02 → D03 → D04`; o gate F1 exige `T08 + D04` para
demonstrar decode real. A implementação do núcleo pode avançar com fixtures de outro
domínio enquanto o adaptador é concluído, sem declarar F1 aceito antecipadamente.

Estimativa inicial apenas para o núcleo 8.6: 10 tarefas em 6 fases, aproximadamente 3–5 semanas
de trabalho de uma pessoa com revisões e CI disponíveis; reestimar após F0 e o baseline da
Decompile 4.0. A 5.0 adiciona D01–D08 em trilha coordenada; não somar as duas estimativas sem
medir interfaces e dependências. Riscos maiores: identidade do auditor, compatibilidade do
store e continuidade real do host. Mitigações: política opt-in, avaliação pura antes do CLI,
pilotos de wake em sequência, fixtures de migração e rollback por não adoção da nova política.
