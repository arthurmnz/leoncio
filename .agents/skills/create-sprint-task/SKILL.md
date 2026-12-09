---
name: create-sprint-task
description: "Skill de decomposição de tarefas para geração padronizada de User Stories e Tasks de Sprint."
---

# Skill: create-sprint-task

Utilize este modelo e critérios sempre que for solicitado a criar ou estruturar tarefas de backlog no vault Obsidian (`~/repository/main-repository/`).

## Nomenclatura e Destino
- Salve a nota em minúsculo kebab-case (`us-xxx-titulo-curto.md`) dentro de `~/repository/main-repository/project/<projeto-slug>/tasks/` ou em subpasta de sprint `~/repository/main-repository/project/<projeto-slug>/tasks/semana-xx/`.
- Toda task deve seguir o esquema de frontmatter de `/home/arthurmnz/code/AGENTS.md`, usando aspas duplas ao redor de wikilinks no YAML (`"[[...]]"`) e nunca usando `[[README]]` isolado.

## Critérios de Qualidade (INVEST)
- Mantenha histórias autossuficientes e com estimativas plausíveis (ex.: `"3 pts (P)"`, `"5 pts (M)"`, `"8 pts (G)"`).
- Descreva critérios de aceitação objetivos no formato Gherkin (Dado/Quando/Então).
- Conecte a task ao MOC do projeto, documentos técnicos (`related_docs`), artefatos de design (`related_design`) e dependências (`depends_on`), e liste a task na seção de tasks de `project/<projeto-slug>/README.md`.
- Quando a demanda envolver abrir uma sprint semanal completa (`semana-xx/`), crie ou atualize também a nota-mãe `00-visao-geral-semana-xx.md` seguindo `.agents/skills/obsidian-vault/references/templates-sprint-e-tasks.md`.

## Template de Saída

```markdown
---
type: task
task_id: "us-xxx"
project: "[[project/<projeto-slug>/README|<Nome do Projeto>]]"
sprint: "semana-xx" # opcional: omitir se não estiver alocada em semana-xx/
status: "backlog" # backlog | em-andamento | em-revisao | concluida
priority: "media" # alta | media | baixa
estimate: "5 pts (M)"
Create_at: YYYY-MM-DD
updated: YYYY-MM-DD
tags:
  - projeto/<projeto-slug>
  - tipo/task
depends_on: []
related_docs: []
related_design: []
---

### [US-XXX] Título Conciso

**Como** [persona/usuário]  
**Eu quero** [funcionalidade ou ação]  
**Para que** [resultado ou agregação de valor]  

---

#### 📋 Descrição e Regras de Negócio
<Contexto funcional, limites de implementação, escopo permitido/proibido e requisitos mínimos>

---

#### ✅ Critérios de Aceite
- **Cenário 1: [Caminho Feliz]**
  - **Dado** <condição prévia do sistema>
  - **Quando** <o usuário realiza a ação>
  - **Então** <o comportamento esperado é validado>

- **Cenário 2: [Tratamento de Falha]**
  - **Dado** <dados incorretos ou indisponibilidade>
  - **Quando** <a chamada é disparada>
  - **Então** <uma resposta de erro apropriada é devolvida>

---

#### 🛠️ Checklist de Execução
- [ ] Implementação de lógica/rotas ou interface
- [ ] Testes unitários/integração
- [ ] Validação de segurança

---

#### 🏷️ Metadados
- **Prioridade:** Alta | Média | Baixa
- **Estimativa:** 5 Story Points / M
- **Trilha / Responsável:** <Ex.: Dev 1 — Módulo X>
- **Dependências:** <Ex.: Semana 01 (`US-001`) ou Nenhuma>
- **Ordem de Merge:** <Ex.: 1º (bloqueante) ou Paralelo após US-XXX>

---

## 🔗 Conexões Obsidian
- **Projeto:** [[project/<projeto-slug>/README|<Nome do Projeto>]]
- **Planejamento da Sprint:** <!-- ex.: [[project/<projeto-slug>/tasks/semana-xx/00-visao-geral-semana-xx|Visão Geral Semana XX]] ou N/A -->
- **Docs Relacionados:** <!-- ex.: [[project/<projeto-slug>/docs/spec-auth|Spec Auth]] ou N/A -->
- **Design Relacionado:** <!-- ex.: [[project/<projeto-slug>/design/design-system|Design System]] ou N/A -->
- **Dependências:** <!-- ex.: [[project/<projeto-slug>/tasks/semana-xx/us-001-setup|US-001]] ou Nenhuma -->
```
