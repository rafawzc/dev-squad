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
| `debugger` | encontra a causa raiz e corrige | verification-loop, error-handling | sonnet |
| `code-reviewer` | revisa correção e qualidade (não edita) | coding-standards, git-workflow | sonnet |
| `security-reviewer` | revisa vulnerabilidades (não edita) | security-review | sonnet |
| `doc-writer` | atualiza README, docs e changelog | codebase-onboarding, architecture-decision-records | haiku |

Quando detectam `go.mod`, os agentes carregam `golang-patterns` e `golang-testing`. Quando detectam Vue no `package.json`, carregam `vue-patterns` (e `e2e-testing` para fluxos de tela).

## Como funciona

```
/ds:equipe <tarefa>
   │
   ├─ 0. triagem            → tarefa claramente pequena? caminho curto (pula 1–2)
   ├─ 1. planner            → plano (você aprova se for médio/grande)
   ├─ 2. architect          → só para mudanças grandes ou arriscadas
   ├─ 3. implementer        → um passo por vez, em paralelo quando os arquivos não se cruzam
   ├─ 4. tester ⇄ debugger  → até 2 rodadas de correção
   ├─ 5. code-reviewer + security-reviewer (em paralelo)
   ├─ 6. verificação final (build, lint, testes)
   └─ 7. doc-writer
```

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

Genéricas: `tdd-workflow`, `coding-standards`, `security-review`, `verification-loop`, `search-first`, `api-design`, `error-handling`, `git-workflow`, `architecture-decision-records`, `blueprint`, `e2e-testing`, `codebase-onboarding`.

Por stack: `golang-patterns`, `golang-testing`, `vue-patterns`.

Orquestração: `equipe`.

## Créditos

As skills são versões enxutas e reorganizadas das skills do [everything-claude-code (ECC)](https://github.com/affaan-m/everything-claude-code), de Affaan Mustafa, sob licença MIT. Os agentes e a orquestração foram escritos para este projeto. Veja [LICENSE](LICENSE).
