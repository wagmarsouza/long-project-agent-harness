# Plano conjunto — Decompile 5.0 e VeriMission 8.6

Estado: proposta de implementação, 10/12/2026. A 5.0 ainda não existe como código ou release.
Plano do núcleo: [v86-plan.md](v86-plan.md). Tarefas: [v86-todo.md](v86-todo.md).
Auditoria de fontes concorrentes: [v86-competitive-audit.md](v86-competitive-audit.md).

**Linha central:** a Decompile fornece unidades físicas e executa decodificação real em cada
wake que encontra faixa pronta. Quando não encontra, executa uma ação técnica que torne uma
faixa decodificável. VeriMission governa a escolha e o recibo; mapa, censo, paridade e revisão
qualificam a observação depois. A pasta local `decompile-0.5.0` é workspace; o nome da próxima
release pública é Decompile 5.0.0, sucessora da 4.0.0 publicada.

## Baseline correto

- A skill local `decompile-0.3.0/decompile` continha o fluxo de reconstrução em estágios,
  grade G0–G4, `closure.py`, um piloto sintético e 29 testes locais aprovados. Não incluía
  censo obrigatório por wake nem mapa técnico pareado.
- A cópia local indicada pelo usuário, `Pacotes de Skills e Harness/skills/decompile-0.4.0`,
  acrescentou regras 9–10, `wake-closeout.md`, `technical-map.md`, três scripts de
  bootstrap/validação e três arquivos de teste; 35 casos locais passaram. A pasta
  `decompile-0.5.0` era byte-idêntica nos arquivos de código/documentação examinados e
  declarava `version: "0.4.0"`; ela não comprovava uma implementação 5.0 independente.
  Após a publicação 4.0, essa pasta foi atualizada com a base do repositório para servir
  de workspace da evolução 5.0.
- O repositório público `wagmarsouza/disasmledger` tinha Decompile 3.0.0 no commit
  `dcff73985cc8e03984a718f293114ae53d211c6b`: qualificação D‑a…D‑f, categorias,
  verificador externo, preservação, grafo declarado e controles conhecidos ruins. A 4.0
  publicada no commit `81fa8e33c6d4142519c41248fc479fecfbc349fc` integra os recursos
  locais sobre essa base, preservando os gates. As sequências **0.3.0 → 0.4.0 locais** e
  **3.0.0 → 4.0.0 publicadas** têm nomenclaturas diferentes; registrar ambas evita
  confundir uma pasta local com um tag público. Usar a 4.0 publicada como baseline da 5.0;
  não voltar ao motor antigo de `decompile-0.4.0`.
- O DisasmLedger é uma família de três skills. A evolução funcional da 5.0 concentra-se
  em `decompile`; `binary-analysis-profile` e `renode-bench` só mudam se um contrato de
  identidade ou testemunha demonstrar necessidade. Registrar a versão própria de cada uma.

## Fronteira entre as duas skills

| Responsabilidade | VeriMission 8.6 | Decompile 5.0 |
| --- | --- | --- |
| Missão, revisão humana, orçamento e aceite | Autoridade canônica em `.harness/state.yaml`. | Consome contrato aprovado; não edita o store. |
| Próxima wake | Seleciona ação autorizada, registra execução/resultado e impede `waiting` global indevido. | Propõe a próxima ação física de decodificação ou pré-requisito com endereços e recursos. |
| “Teto” | Recusa como estado terminal, cria unidade filha de desbloqueio e exige mudança de método. | Converte bloqueio genérico em alvo técnico: faixa, chamada indireta, tabela, ABI, export ou ferramenta. |
| Evidência de domínio | Recebe recibo neutro, vincula ao candidato/ciclo e governa claims. | Produz bytes/instruções, identidade da imagem, ferramenta/configuração, mapa/censo e limites semânticos. |
| Parecer independente | Gate sobre candidato e critérios quando política adotada. | Verifica se decode, fonte, build, paridade e D‑a…D‑f realmente sustentam a afirmação. |
| Fonte técnica persistente | Referencia artefatos por hash. | `mapa_xxx.md` + `mapa_xxx.tsv` são o repositório técnico do alvo, sem duplicar autoridade de missão. |

Interface proposta, versionada e estrita: `disasm-wake-action-v1` (proposta somente de leitura)
e `disasm-decode-observation-v1` (resultado físico). A ação nomeia target SHA-256, unidade,
faixa/endereço e modo, bytes esperados ou seu hash, backend/capacidades, configuração,
dependências, budget de execução, artefato de destino e teste de discriminação. Uma imagem
filha extraída de firmware inclui hash/offset do pai, receita e versão da extração, hash e
tamanho do filho; o espaço de endereços da faixa é declarado. O resultado nomeia ação/run,
hash da imagem e da faixa, versão do backend, argv efetivo, saída nova, instruções
decodificadas, pontos desconhecidos, falha tipada, escopo inspecionado e hashes de artefato. O núcleo
confere estrutura, frescor e autorização; o domínio confere semântica específica. Nenhum
campo `passed: true` ou score geral promove automaticamente função ou claim.

## Extração dos concorrentes para a 5.0

| Fonte concreta | Adaptação proposta | Prova necessária | Limite |
| --- | --- | --- | --- |
| [Auto-RE-Agent: `backend/protocol.py`](https://github.com/Vandermoore/auto-re-agent/blob/afefaa1659f7b271d228ff1cb6abae80cbdbaa97/src/re_agent/backend/protocol.py) e [`backend/exports.py`](https://github.com/Vandermoore/auto-re-agent/blob/afefaa1659f7b271d228ff1cb6abae80cbdbaa97/src/re_agent/backend/exports.py) | Declarar capacidades `asm`, `xrefs`, `cfg`, `pcode`, `structs` e consumir export congelado por schema. | Falta de campo, endereço divergente ou backend sem capacidade recusa a ação; saída de outro alvo não é aceita. | Não importar backend Python nem assumir Ghidra instalado. |
| [Auto-RE-Agent: `parity/engine.py`](https://github.com/Vandermoore/auto-re-agent/blob/afefaa1659f7b271d228ff1cb6abae80cbdbaa97/src/re_agent/parity/engine.py) | Diagnóstico por dimensões (estrutura, chamadas, CFG, memória, comportamento) com status e origem separados. | Caso divergente em dimensão crítica aparece mesmo com score agregado alto. | Heurística/paridade estrutural não substitui D‑f nem prova equivalência. |
| [Auto-RE-Agent: `core/knowledge_graph.py`](https://github.com/Vandermoore/auto-re-agent/blob/afefaa1659f7b271d228ff1cb6abae80cbdbaa97/src/re_agent/core/knowledge_graph.py) | Projeção consultável do mapa, callgraph e evidências para escolher bloqueadores de alto alcance. | Retração ou mudança de bytes invalida nós/arestas derivados; regeneração reproduz o resultado. | Não criar segundo ledger mutável independente; não inferir verdade de nome/aresta. |
| [Graph Engineering: `evidence_loop/loop.py`](https://github.com/poweredbyGEN/graph-engineering/blob/42b36761b7460cbfa98b453494c35e98785fcc41/loops/evidence_loop/loop.py) | Fingerprint de falha por ação técnica e feedback finito. | Erro repetido escolhe unidade/método diferente na próxima wake. | Parar uma tentativa repetitiva não para a missão. |
| [VeriHarness: `evidenceclaim.py`](https://github.com/SKZL-AI/veriharness/blob/047f966676a8734998c4802d14b4685b66a50f0e/src/hoh/evidenceclaim.py) | Claims de função/struct/constante vinculadas a sujeito, bytes, candidato e execução. | Nome plausível sem cadeia decodificada permanece hipótese. | Hash não autentica interpretação nem reviewer. |
| [Completely: `evaluator.md`](https://github.com/23ag1/completely/blob/be0dd058891a573d02ea8f3ec75c7f4bf7e2391a/plugin/agents/evaluator.md) | Parecer independente examina o caminho real `decode-run` e controles negativos. | Teste apenas de parser, dry run ou mock da operação nuclear não basta para aprovação comportamental. | A instrução read-only do agente não é isolamento do sistema; não importar hooks Claude nem transformar parecer humano em espera global. |
| [Beads](https://github.com/gastownhall/beads) | Grafo de faixas e dependências para identificar decode pronto; dependência humana vinculada à unidade específica. | Ciclo, dependência ausente e unidade pronta preterida são detectáveis; parecer pendente não esvazia a fila física. | Não incorporar Dolt nem um segundo store mutável. |
| [GSD Core](https://github.com/open-gsd/gsd-core) | Contexto de retomada compacto por unidade, derivado de mapa/censo/último recibo. | Wake nova reconstrói alvo, hipótese e próximo endereço sem reler toda a missão nem perder limites da evidência. | Resumo não é evidência e não decide promoção. |
| [REA](https://github.com/morluto/rea) e [Reverse Engineer Anything](https://github.com/Speedrunlab/reverse-engineer-anything) | Classificação do alvo e escolha de adaptador conforme capacidades disponíveis. | Tipo/mode ISA errado ou capacidade ausente falha explicitamente; backend substituído produz a mesma estrutura de observação. | Suporte multi ferramenta fica condicionado a adaptadores e fixtures reais. |
| [REA: recuperação](https://github.com/morluto/rea/blob/7a22ed85680037153832a72825d93ef92f6b43cc/.agents/skills/reverse-engineer-anything/references/connection-and-recovery.md) e [Citadel: tentativas](https://github.com/SethGammon/Citadel/blob/3c317a0bf13f147efaa695db7c24117349119d07/docs/OPERATION_RECOVERY.md) | Separar timeout do host, backend e alvo; persistir `pending/completed/unknown` por decode. | Resposta perdida não dispara a mesma análise novamente; artefato retido é reconciliado e outras faixas avançam. | Não presumir cancelamento após timeout. |
| [Speedrunlab: camadas e negativas](https://github.com/Speedrunlab/reverse-engineer-anything/blob/315d033c94acb08cf2155a7cf08144c138f15136/SKILL.md) e [Prime Agent: escopo lido](https://github.com/PrimeIntellect-ai/prime-agent/blob/04c031cc2f4178bf41842f3635ca6b644316f4b6/skills/rlm-review-evidence/SKILL.md) | Cadeia pai–filho da imagem extraída; observação/inferência/desconhecido e negativa limitada às faixas varridas. | Claim sobre filho aponta ao original; amostra parcial não permite concluir ausência em toda a imagem. | Estender a identidade binária já existente, sem duplicar o perfil. |

## Protocolo antiteto do DisasmLedger

Uma wake da 5.0 começa com o target, mapa, censo e missão atuais; procura **trabalho técnico
decodificável** antes de qualquer relatório. O seletor não toma `testable_now` como lista de
endereços para decode: o `closure.py` atual só identifica fechamento de dependências para
teste diferencial. A 5.0 precisa de um inventário separado de faixas e bloqueios, derivado do
mapa técnico e da identidade binária. Um `unknown_calls` ou ausência de adjacency nunca vira
função pronta por conveniência.

Se há faixa pronta e ação autorizada, o núcleo reserva a unidade sob revisão esperada; a
wake executa decode real por backend aprovado e
registra os bytes/instruções ou a falha concreta. Depois atualiza o mapa pareado, memória e
censo. Uma falha de decode não é progresso semântico, mas conta como tentativa com evidência;
a próxima wake não repete a mesma ação sem mudança técnica. Se a resposta do host se perde,
o resultado fica `unknown` até reconciliação e outras faixas continuam. Se não há faixa pronta, a wake
executa **um pré-requisito que destrave decode**: recuperar alvo indireto, normalizar mapa de
memória, resolver modo ISA, segmentar tabela, construir exportador ou reparar ferramenta.
Ela não se encerra apenas com censo `delta: 0` e barra bonita. Pendência de parecer/revisão
em uma unidade não impede a próxima faixa pronta.

“Teto” vira `decode-unblock` associado a endereços e a uma hipótese limitada, nunca
`mission_complete`. O registro contém: universo restante; endereços ainda não decodificados;
classes de bloqueio; métodos e saídas anteriores; próximo método distinto; condição de
retorno à operação nuclear. A cada wake, o núcleo exige recibo de execução; o DisasmLedger
exige que o recibo identifique bytes/faixa ou pré-requisito físico. A unidade filha não ganha
G3/G4, não altera denominador e não autoriza rebase de oracles.

O fechamento 4.0 continua obrigatório: memória, mapa e censo em toda wake. A 5.0 adiciona
um gate anterior: **houve ação técnica real ou parada legítima demonstrada?** O validador
de censo não deve ser confundido com esse gate. Em caso de erro no mapa/censo após decode,
preservar resultado físico e registrar wake incompleta, sem refazer comando de efeito
desconhecido. O próximo ciclo reconcilia artefatos antes de nova execução.

## Etapas de implementação da 5.0

### D01 — baseline e compatibilidade

Partir do commit/tag Decompile 4.0 publicado. Executar suites de `decompile`,
`binary-analysis-profile` e `renode-bench`, pilotos e validação do pacote extraído.
Congelar formatos `decompile-closure-report-v2`, D‑a…D‑f, mapa/censo 4.0 e interfaces
de VeriMission 8.4/8.5. Registrar o que é fato atual, não confundir pasta antiga 0.5.0
com uma 5.0 pronta. Gate: regressão inicial e matriz de migração disponíveis.

### D02 — contrato de ação física

Arquivos previstos: `scripts/decode_actions.py`, `assets/templates/decode-action.example.json`,
`references/wake-decode.md`. Especificar esquemas estritos de ação/observação, identidades
de target/faixa, operação nuclear, pré-requisito, backend e orçamento. Congelar seleção
antes da execução; saída de outra faixa, imagem, modo ISA ou contexto é recusada. Incluir
cadeia pai–filho para alvos extraídos e ID da reserva `wake-claim`. Gate: fixtures rejeitam
troca de endereço/bytes, duplicação de ação, resultado antigo e filho sem proveniência.

### D03 — seletor de próxima unidade

Usar mapa TSV/Markdown e perfil binário para listar faixas `ready`, `needs_prerequisite` e
`external_dependency`. Seleção determinística por dependência desbloqueada e ID estável;
revalidar bytes/grade/unknown calls. `closure.py` continua para teste diferencial,
sem mudança silenciosa de significado. Gate: se uma faixa pronta existe, proposta é decode;
se nenhuma existe, proposta nomeia pré-requisito específico. Projeção antiga do mapa ou da
missão é invalidada por hash/revisão. Censo sem ação não satisfaz.

### D04 — execução por backend aprovado

Primeira fatia: um backend de export congelado ou argv de decode explicitamente aprovado,
sem shell, com timeout, limites de tamanho, hash de ferramenta/configuração e saída fresca.
Não instalar Ghidra/Capstone. Protocolo de capacidades permite acrescentar backend depois.
Gate: executar o caminho real com fixture de ferramenta; retorno zero sem instrução, modo
errado, output velho, timeout, bytes divergentes e arquivo fora do projeto falham.
Registrar `pending` antes da chamada e resultado `completed|failed|unknown` depois; timeout
do host não é confundido com timeout do backend nem interpretado como cancelamento. Reconciliar
saída já gravada antes de repetir, com outras faixas disponíveis mantendo a wake produtiva.

### D05 — bloqueadores e mudança de método

Conectar `decode-unblock` ao step-back do VeriMission: jump tables, tabelas literais,
modo ISA, layout de struct, chamada indireta, lacuna de inventário e ferramenta ausente.
Cada alternativa tem comando/teste e observação esperada; fingerprint evita repetir a
mesma tentativa renomeada. Gate: duas falhas iguais selecionam método ou unidade distinta,
mantendo wakes ativas e contagem de progresso honesta.

### D06 — integração mapa/censo e evidência de claims

Adicionar `wake_action` validado ao closeout 4.0. Depois de decode, promover o par
Markdown/TSV por fluxo seguro e gerar memória/censo com deltas derivados. Claims sobre
função, struct e constante apontam para faixa/bytes, instruções ou execução adequada;
nomes e similaridade ficam hipóteses. Cada claim indica cobertura física, faixas realmente
vistas, varredura programática, lacunas e truncamento; negativa vale apenas no escopo
examinado. Gate: censo válido sem ação não fecha wake ativa; decode real com falha na
promoção preserva observação e marca incompleto; amostra parcial não sustenta ausência
em todo o binário.

### D07 — paridade e estrutura opcionais, sem inflação

Aceitar export P-code/CFG apenas com original, faixa, ferramenta/configuração e cobertura
de nós/arestas declarados. Produzir diagnósticos por dimensão e desconhecidos explícitos;
nenhum score global substitui compilação/execução, D‑f ou auditoria. Grafo de conhecimento
é projeção regenerável do mapa/callgraph, não novo store. Gate: omissão de edge/caso,
score alto com divergência crítica e P-code de outra imagem não qualificam.
Essa etapa é uma extensão independente: não bloqueia a release do ciclo de decode se
seus diagnósticos ainda não tiverem evidência suficiente. Pode seguir numa versão menor
subsequente, preservado o contrato de export da D02.

### D08 — integração VeriMission e release

O adaptador emite `disasm-wake-action-v1` / `disasm-decode-observation-v1`, e o núcleo 8.6
decide autorização, continuidade e fechamento. Testar com host wake simulado, revisão humana
pendente e múltiplas unidades; no mínimo três wakes consecutivas executam decode quando há
faixas prontas. Duas wakes concorrentes não decodificam a mesma faixa. Perda de resposta
preserva `unknown` e admite avanço em outra unidade. Testar segundo domínio no núcleo para
evitar lógica RE universal.
Executar CI Windows/Linux, pacote final extraído, skill validator, paridade de arquivos,
piloto com ferramenta real **se disponível** e relatar seu escopo exato. Publicar a 5.0
apenas após evidência de funcionamento e revisão; não usar testes sintéticos como prova
de firmware ou hardware.

## Dependências e ordem

`D01 → D02 → D03 → D04 → D05 → D06`; `D02 + D04 → D07`;
`VeriMission T08 + D06 → D08`. D07 não é pré-requisito da D08.

O núcleo 8.6 e o domínio 5.0 podem evoluir em paralelo após congelarem juntos os dois
schemas de wake. A publicação da 4.0 precede D01. A 5.0 não altera automaticamente
missões existentes nem cria scheduler; usa wakes do host já autorizadas. Aprovação humana
necessária para uma revisão de missão permanece pendência paralela: a próxima wake
continua decodificando outras faixas autorizadas.
