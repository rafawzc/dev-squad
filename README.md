# dev-squad

Uma equipe de desenvolvimento inteira dentro do Claude Code: 9 subagentes especializados, cada um com as skills certas pré-carregadas, coordenados por uma única skill (`/ds:equipe`).

Funciona em qualquer linguagem. Tem skills extras para **Go**, **Vue 3**, **Python** (FastAPI, PostgreSQL, Alembic, LangGraph) e **Next.js/React**, carregadas só quando o projeto usa essas stacks.

## A equipe

| Agente | Papel | Skills pré-carregadas | Modelo |
| --- | --- | --- | --- |
| `planner` | quebra a tarefa em passos do tamanho de um PR | blueprint, search-first | sonnet (opus quando a tarefa pede) |
| `architect` | design, contratos e ADRs | architecture-decision-records, api-design, error-handling | opus |
| `implementer` | implementa um passo com TDD | tdd-workflow, coding-standards, error-handling | sonnet |
| `tester` | escreve e roda testes, cobertura e verificação | tdd-workflow, verification-loop | sonnet |
| `debugger` | encontra a causa raiz e corrige | systematic-debugging, verification-loop, error-handling | sonnet |
| `code-reviewer` | revisa em 2 etapas: aderência ao pedido e qualidade (não edita) | coding-standards, git-workflow | sonnet |
| `security-reviewer` | revisa vulnerabilidades (não edita) | security-review | sonnet |
| `doc-writer` | atualiza README, docs e changelog | codebase-onboarding, architecture-decision-records | haiku |
| `researcher` | pesquisa no código, nas docs e na web e devolve um resumo curto (não edita) | — | haiku |

Quando detectam `go.mod`, os agentes carregam `golang-patterns` e `golang-testing`. Quando detectam Vue no `package.json`, carregam `vue-patterns` (e `e2e-testing` para fluxos de tela). Quando detectam `pyproject.toml`, carregam `python-patterns` e `python-testing`, mais `fastapi-patterns`, `postgres-patterns`, `database-migrations` e `langgraph-workflows` conforme o que a mudança toca. Quando detectam Next/React no `package.json`, carregam `nextjs-patterns` e `react-testing`. Mudanças em contrato entre front e back usam `contract-first`; Docker usa `docker-patterns`; integrações externas começam por `documentation-lookup`. Se o `AGENTS.md`/`CLAUDE.md` do projeto mapear áreas para outras skills (por exemplo, as do plugin `aph`), os agentes carregam essas também. Quando a mudança mexe em tela, componente, formulário, estilo ou texto, carregam `ui-ux-design`. Quando recebem apontamentos de revisão para corrigir, carregam `receiving-code-review`.

## Como funciona

```
/ds:equipe <tarefa>
   │
   ├─ 0. triagem            → tarefa claramente pequena? caminho curto (pula 1–2)
   ├─ 0b. brainstorming     → só se o pedido estiver vago: perguntas, abordagens e uma spec
   ├─ 1. planner            → plano (você aprova se for médio/grande)
   ├─ 2. architect          → só para mudanças grandes ou arriscadas
   ├─ 3. implementer        → um passo por vez, com TDD e auto-revisão; responde DONE / NEEDS_CONTEXT / BLOCKED
   ├─ 4. tester ⇄ debugger  → até 2 rodadas
   ├─ 5. code-reviewer (pedido + qualidade) + security-reviewer, em paralelo
   ├─ 6. verificação final  → nada de "pronto" sem evidência
   └─ 7. doc-writer
```

Durante a execução, a equipe mantém um diário em `.ds/progress.md` (ignorado pelo git). Planos, relatórios e diffs ficam em arquivos ali, não na conversa: assim o fluxo sobrevive à compactação do contexto e gasta menos tokens. Depois do plano aprovado, ela só para para perguntar algo irreversível, sensível em segurança, com efeito fora do repositório (push, PR, deploy) ou se o plano estiver quebrado. As outras decisões ela toma e registra no diário.

Você também pode chamar qualquer agente sozinho, por exemplo: *"use o security-reviewer no diff atual"*.

## Economia de tokens

- **Modelos:** `researcher` e `doc-writer` usam Haiku; o `architect` usa Opus e os demais usam Sonnet, ambos com `effort: medium`. O `architect` só é chamado em mudanças grandes ou arriscadas, então o custo extra é pequeno. Fora ele, o Opus nunca entra sozinho: o `planner` só roda nele quando a tarefa é grande, envolve vários subsistemas, cria arquitetura nova ou toma uma decisão cara de desfazer (ou quando o `AGENTS.md` do projeto manda). O motivo fica no diário.
- **Versão dos modelos:** os agentes usam os apelidos `haiku`, `sonnet` e `opus`, que apontam para o modelo mais novo de cada família conhecido pelo Claude Code instalado (na 2.1.355: Haiku 5.5, Sonnet 5.6 e Opus 5.6). Para receber modelos novos, rode `claude update`; o plugin não precisa mudar.
- **Pesquisa barata:** buscas no código, docs longas e pesquisas na web vão para o `researcher`, que devolve só o resumo.
- **Saída compacta:** o plugin traz um hook (`hooks/compact_output.py`) que, antes de rodar comandos ruidosos (testes, linters, instalações, builds), passa a saída por um filtro: tira cores e barras de progresso, junta linhas repetidas e, se passar de 120 linhas, mantém o começo, o fim e todas as linhas com cara de erro do meio. A saída completa fica em `~/.cache/ds-output/`. O código de saída do comando é preservado. Comandos compostos (`|`, `&&`, `;`) não são alterados.
  - Para ver a saída inteira de um comando: `DS_RAW=1 <comando>`. Para desligar o filtro: `DS_COMPACT=0`.
  - O hook não concede permissões. Como o comando é reescrito, regras de permissão como `Bash(uv run pytest:*)` passam a ver o comando reescrito e podem voltar a pedir confirmação.
  - Testes: `uv run --no-project --with pytest pytest tests`.
- **Sessão principal:** use Sonnet (`/model sonnet`) com esforço medium e troque para Opus só para planejar algo grande. Prefira `/ds:solo` e uma tarefa por sessão, com `/clear` entre elas.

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

### Plugin `aph` (skills de domínio, opcional)

O mesmo marketplace tem um segundo plugin, `aph`, com skills para produtos feitos de agentes LLM que pesquisam mercado e vendem produtos digitais. Ele fica separado para não disparar em projetos que não precisam dele: instale só no projeto (escopo `project`).

```
/plugin install aph@dev-squad
```

| Skill | Para quê |
| --- | --- |
| `llm-cost-control` | Gateway de LLM (OpenRouter): tiers de modelo, registro de uso, tetos de custo antes da chamada, retries restritos |
| `agent-security-hardening` | Conteúdo externo como dado, prompt injection, validação da saída do modelo antes de agir |
| `spend-guardrails` | Orçamentos aprovados por humano, limites em código, dry-run, circuit breaker para anúncios e gastos externos |
| `approval-ledger` | Aprovações humanas vinculadas a versão e hash, transições com guarda, despacho único, auditoria |
| `market-research` | Padrões de evidência: fonte e data, observação × inferência × hipótese, evidência contrária |
| `competitor-analysis` | Camadas de concorrentes, rubricas 1–5 ancoradas em evidência, lacunas, cards de perfil |
| `structured-extraction` | Parser/regex primeiro, LLM só para o resíduo, saída validada |
| `content-dedup` | Hash de conteúdo para ingestão idempotente e cache de análises |
| `llm-evals` | Evals offline com pytest, graders de código e de modelo, gate de regressão |
| `agent-loop-design` | Loops limitados (criar → auditar → revisar) com saída decidível e humano no fim |
| `metric-reconciliation` | Explicar a diferença entre métricas de fontes diferentes antes de agir |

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
| Por stack | `golang-patterns`, `golang-testing`, `vue-patterns`, `python-patterns`, `python-testing`, `fastapi-patterns`, `postgres-patterns`, `database-migrations`, `langgraph-workflows`, `nextjs-patterns`, `react-testing`, `docker-patterns` |
| Integração | `contract-first` (OpenAPI → tipos TypeScript), `documentation-lookup` (docs atuais via Context7 ou páginas oficiais) |
| Onboarding | `codebase-onboarding` |
| Orquestração | `equipe` (time completo), `solo` (modo econômico) |
| Meta | `writing-skills` (criar e melhorar skills) |

Cada `SKILL.md` é enxuto, porque é pré-carregado nos agentes. O conteúdo aprofundado fica em `references/`, que os agentes só leem quando precisam.

## Créditos

As skills são versões enxutas, reorganizadas e ampliadas das skills do [everything-claude-code (ECC)](https://github.com/affaan-m/everything-claude-code), de Affaan Mustafa, e do [Superpowers](https://github.com/obra/superpowers), de Jesse Vincent, ambos sob licença MIT. Os agentes e a orquestração foram escritos para este projeto, com padrões inspirados no Superpowers. Veja [LICENSE](LICENSE).
