# dev-squad

Uma equipe de desenvolvimento inteira dentro do Claude Code: 8 subagentes especializados, cada um com as skills certas pré-carregadas, coordenados por uma única skill (`/ds:equipe`).

Funciona em qualquer linguagem. Tem skills extras para **Go** e **Vue 3**, carregadas só quando o projeto usa essas stacks.

## A equipe

| Agente | Papel | Skills pré-carregadas | Modelo |
| --- | --- | --- | --- |
| `planner` | quebra a tarefa em passos do tamanho de um PR | blueprint, search-first | opus |
| `architect` | design, contratos e ADRs | architecture-decision-records, api-design, error-handling | opus |
| `implementer` | implementa um passo com TDD | tdd-workflow, coding-standards, error-handling | sonnet |
| `tester` | escreve e roda testes, cobertura e verificação | tdd-workflow, verification-loop | sonnet |
| `debugger` | encontra a causa raiz e corrige | systematic-debugging, verification-loop, error-handling | sonnet |
| `code-reviewer` | revisa em 2 etapas: aderência ao pedido e qualidade (não edita) | coding-standards, git-workflow | sonnet |
| `security-reviewer` | revisa vulnerabilidades (não edita) | security-review | sonnet |
| `doc-writer` | atualiza README, docs e changelog | codebase-onboarding, architecture-decision-records | haiku |

Quando detectam `go.mod`, os agentes carregam `golang-patterns` e `golang-testing`. Quando detectam Vue no `package.json`, carregam `vue-patterns` (e `e2e-testing` para fluxos de tela). Quando a mudança mexe em tela, componente, formulário, estilo ou texto, carregam `ui-ux-design`. Quando recebem apontamentos de revisão para corrigir, carregam `receiving-code-review`.

## Como funciona

```
/ds:equipe <tarefa>
   │
   ├─ 0. triagem            → tarefa claramente pequena? caminho curto (pula 1–2)
   ├─ 0b. brainstorming     → só se o pedido estiver vago: perguntas, abordagens e uma spec
   ├─ 1. planner            → plano (você aprova se for médio/grande)
   ├─ 2. architect          → só para mudanças grandes ou arriscadas
   ├─ 3. implementer        → um passo por vez, com TDD e auto-revisão; responde DONE / NEEDS_CONTEXT / BLOCKED
   ├─ 4. tester ⇄ debugger  → até 2 rodadas; a 2ª no Opus
   ├─ 5. code-reviewer (pedido + qualidade) + security-reviewer, em paralelo
   ├─ 6. verificação final  → nada de "pronto" sem evidência
   └─ 7. doc-writer
```

Durante a execução, a equipe mantém um diário em `.ds/progress.md` (ignorado pelo git). Planos, relatórios e diffs ficam em arquivos ali, não na conversa: assim o fluxo sobrevive à compactação do contexto e gasta menos tokens. Depois do plano aprovado, ela só para para perguntar algo irreversível, sensível em segurança, com efeito fora do repositório (push, PR, deploy) ou se o plano estiver quebrado. As outras decisões ela toma e registra no diário.

Você também pode chamar qualquer agente sozinho, por exemplo: *"use o security-reviewer no diff atual"*.

## Instalação

No Claude Code:

```
/plugin marketplace add rafawzc/dev-squad
/plugin install ds@dev-squad
```

Ou pelo terminal:

```powershell
claude plugin marketplace add rafawzc/dev-squad
claude plugin install ds@dev-squad
```

## Uso

```
/ds:equipe adicionar paginação no endpoint GET /orders
/ds:equipe corrigir o bug do carrinho que zera ao trocar de página
```

### Modo solo (economia de tokens)

```
/ds:solo adicionar filtro por status na listagem de pedidos
```

O Claude faz tudo na própria conversa: planeja, implementa com TDD, depura e verifica, mantendo o diário em `.ds/progress.md`. Só no final ele chama subagentes, para **uma revisão independente** (code-reviewer, mais o security-reviewer quando houver superfície de risco). A qualidade é a mesma do `/ds:equipe`, com muito menos agentes iniciados.

| Use `/ds:solo` | Use `/ds:equipe` |
| --- | --- |
| tarefa pequena ou média, numa área do código | tarefa grande, vários módulos ou arquitetura nova |
| plano claro | o design é a parte difícil |
| quer economizar o limite | quer revisão a cada passo |

Os dois modos usam o mesmo diário, então um pode continuar o trabalho do outro.

### Criando e melhorando skills

```
cria uma skill com as convenções de API do meu time
a skill vue-patterns não está sendo usada, melhora a descrição dela
```

A skill `writing-skills` ensina a escrever a descrição para a skill ser acionada na hora certa, a manter o `SKILL.md` enxuto, a testar a skill antes de publicar e a publicar uma versão nova do plugin.

### Chamando um agente sozinho

Pedindo em linguagem natural (o Claude escolhe pelo nome/descrição):

```
chama o tester pra cobrir o pacote de pedidos
manda o security-reviewer olhar meu diff
```

Ou forçando com `@` (digite `@` e escolha na lista):

```
@agent-ds:tester cobre com testes o handler de pagamento
@agent-ds:debugger o go test ./internal/orders está falhando
```

Ou a sessão inteira como um agente:

```powershell
claude --agent ds:tester
```

## Skills incluídas

| Área | Skills |
| --- | --- |
| Planejamento | `brainstorming`, `blueprint`, `search-first`, `architecture-decision-records` |
| Código | `coding-standards` (clean code, SOLID, refatoração), `error-handling`, `api-design` |
| Testes e qualidade | `tdd-workflow`, `verification-loop`, `e2e-testing`, `systematic-debugging` |
| Revisão | `receiving-code-review`, `security-review` |
| Interface | `ui-ux-design` (UX, estados de tela, design system, acessibilidade WCAG 2.2 AA) |
| Git | `git-workflow` (worktrees e finalização de branch) |
| Por stack | `golang-patterns`, `golang-testing`, `vue-patterns` |
| Onboarding | `codebase-onboarding` |
| Orquestração | `equipe` (time completo), `solo` (modo econômico) |
| Meta | `writing-skills` (criar e melhorar skills) |

Cada `SKILL.md` é enxuto, porque é pré-carregado nos agentes. O conteúdo aprofundado fica em `references/`, que os agentes só leem quando precisam.

## Créditos

As skills são versões enxutas, reorganizadas e ampliadas das skills do [everything-claude-code (ECC)](https://github.com/affaan-m/everything-claude-code), de Affaan Mustafa, e do [Superpowers](https://github.com/obra/superpowers), de Jesse Vincent, ambos sob licença MIT. Os agentes e a orquestração foram escritos para este projeto, com padrões inspirados no Superpowers. Veja [LICENSE](LICENSE).
