# Product Requirements Document
## Multi-Agent Software Developer System with Human-in-the-Loop
**Version:** 2.0  
**Date:** March 2026  
**Status:** Draft  
**Changes:** LLM switched to Google Gemini · UI switched to Streamlit · GitHub push tool added

---

## 1. Overview

### 1.1 Product Summary
A LangGraph-powered multi-agent system that acts as an automated software developer. Given a natural language prompt, the system orchestrates three specialized AI agents — Planner, Architect, and Coder — to produce a complete, multi-file software project with documentation. A human-in-the-loop (HITL) approval gate is placed between each agent stage, ensuring quality control and user alignment at every step before proceeding.

### 1.2 Goals
- Automate the end-to-end software development workflow from idea to code
- Maintain human oversight and control at each pipeline stage
- Produce production-ready, multi-file project output with documentation
- Provide a structured, repeatable process grounded in real engineering practices

### 1.3 Non-Goals
- Executing or running the generated code (out of scope for v1)
- Supporting real-time collaboration between multiple human users
- Supporting Git providers other than GitHub in v1 (GitLab, Bitbucket deferred)
- Autonomous debugging or test execution

---

## 2. Background & Motivation

Modern AI coding tools (Copilot, Cursor, etc.) operate at the line or function level. There is a gap for tools that operate at the **project level** — taking a high-level idea and producing a coherent, structured codebase. By decomposing the process into discrete, reviewable stages (planning → architecture → coding), we mirror how skilled engineering teams work and insert human judgment where it matters most.

LangGraph is selected as the orchestration framework because it:
- Natively supports stateful, multi-step agent pipelines
- Has first-class support for human-in-the-loop interrupts via `interrupt_before` / `interrupt_after`
- Provides a clear graph-based mental model that maps directly to our pipeline stages
- Allows conditional edges for handling approval, rejection, and revision flows

---

## 3. User Personas

| Persona | Description | Primary Need |
|---|---|---|
| **Solo Developer** | Indie developer or freelancer building an MVP | Fast scaffolding of new projects from an idea |
| **Tech Lead** | Senior engineer on a team | Generating boilerplate and reviewing AI-proposed architecture |
| **Non-technical Founder** | Has a product idea, limited coding skill | Turning requirements into a structured codebase they can hand to developers |
| **Engineering Educator** | Teaching software design | Using the pipeline to demonstrate architecture and planning practices |

---

## 4. System Architecture

### 4.1 High-Level Pipeline

```
User Prompt
     │
     ▼
┌──────────┐     HITL Checkpoint #1     ┌─────────────┐     HITL Checkpoint #2     ┌────────┐
│  PLANNER  │ ─────────────────────────▶ │  ARCHITECT  │ ─────────────────────────▶ │ CODER  │
│  Agent   │   Approve / Reject / Edit   │    Agent    │   Approve / Reject / Edit   │ Agent  │
└──────────┘                             └─────────────┘                             └────────┘
                                                                                          │
                                                                                          ▼
                                                                                   Final Output
                                                                           (Multi-file project + docs)
```

### 4.2 LangGraph State Graph

The system is modeled as a `StateGraph` with the following nodes and edges:

**Nodes:**
- `planner` — Runs the Planner agent
- `human_review_plan` — HITL interrupt: user reviews and approves/rejects/edits the plan
- `architect` — Runs the Architect agent
- `human_review_architecture` — HITL interrupt: user reviews and approves/rejects/edits the architecture
- `coder` — Runs the Coder agent
- `github_push` — GitHub Push Tool: prompts user, creates repo and pushes code if approved
- `end` — Terminal node, delivers final output

**Edges:**
- `planner → human_review_plan`
- `human_review_plan → planner` (if rejected/revision requested)
- `human_review_plan → architect` (if approved)
- `architect → human_review_architecture`
- `human_review_architecture → architect` (if rejected/revision requested)
- `human_review_architecture → coder` (if approved)
- `coder → github_push`
- `github_push → end`

**Shared State Schema (`AgentState`):**
```python
class AgentState(TypedDict):
    user_prompt: str
    plan: Optional[PlanOutput]
    architecture: Optional[ArchitectureOutput]
    code_output: Optional[CodeOutput]
    human_feedback: Optional[str]       # Feedback text from HITL checkpoints
    revision_count: dict                # Track revisions per stage
    current_stage: str                  # "planning" | "architecture" | "coding" | "github"
    status: str                         # "in_progress" | "approved" | "rejected"
    github_result: Optional[GithubResult]  # Populated after GitHub Push Tool runs
```

---

## 5. Agent Specifications

### 5.1 Planner Agent

**Purpose:** Transform the raw user prompt into a detailed, structured software specification.

**Input:** `user_prompt: str`

**Output (`PlanOutput`):**
```json
{
  "project_name": "string",
  "summary": "string (2-3 sentence overview)",
  "goals": ["list of primary goals"],
  "features": [
    {
      "name": "string",
      "description": "string",
      "priority": "must-have | nice-to-have"
    }
  ],
  "tech_stack": {
    "language": "string",
    "framework": "string",
    "database": "string (if applicable)",
    "other": ["any other tools/libraries"]
  },
  "constraints": ["list of constraints or non-goals"],
  "open_questions": ["ambiguities that need resolution"],
  "estimated_complexity": "low | medium | high"
}
```

**System Prompt Directives:**
- Act as an experienced tech lead writing a requirements document
- Be specific and unambiguous — avoid vague language
- Flag any assumptions made due to underspecified input
- Suggest the simplest viable tech stack unless the user specified otherwise
- Include edge cases and failure modes in open questions

**Revision Behavior:** If the human reviewer provides feedback at HITL Checkpoint #1, the Planner re-runs with the original prompt + feedback appended. The revision count is tracked; after 3 revisions, the system flags a warning.

---

### 5.2 Architect Agent

**Purpose:** Transform the plan into a concrete project structure, defining files, modules, and their responsibilities.

**Input:** `plan: PlanOutput`

**Output (`ArchitectureOutput`):**
```json
{
  "project_structure": {
    "root": "project-name/",
    "files": [
      {
        "path": "src/main.py",
        "responsibility": "Entry point. Initializes app and routes.",
        "depends_on": ["src/router.py", "src/config.py"],
        "exports": ["app"]
      }
    ]
  },
  "data_models": [
    {
      "name": "User",
      "fields": [{"name": "id", "type": "UUID"}, {"name": "email", "type": "str"}],
      "relationships": ["has_many: Post"]
    }
  ],
  "api_contracts": [
    {
      "endpoint": "POST /api/users",
      "request_body": {"email": "str", "password": "str"},
      "response": {"id": "UUID", "email": "str"},
      "errors": ["400 Bad Request", "409 Conflict"]
    }
  ],
  "key_design_decisions": ["string descriptions of major choices and why"],
  "external_dependencies": [{"package": "fastapi", "version": ">=0.100", "reason": "string"}]
}
```

**System Prompt Directives:**
- Act as a senior software architect designing a system before any code is written
- Ensure every feature in the plan maps to at least one file/module
- Apply separation of concerns — no single file should have more than one major responsibility
- Prefer flat, simple structures over deeply nested hierarchies for small/medium projects
- Explicitly document dependencies between modules (what imports what)

**Revision Behavior:** Same as Planner — accepts feedback from HITL Checkpoint #2 and re-runs with feedback injected.

---

### 5.3 Coder Agent

**Purpose:** Implement the architecture by generating complete, working code for every file, plus a README.

**Input:** `plan: PlanOutput` + `architecture: ArchitectureOutput`

**Output (`CodeOutput`):**
```json
{
  "files": [
    {
      "path": "src/main.py",
      "content": "# full file content as string",
      "language": "python"
    }
  ],
  "readme": "# full README.md content as string",
  "setup_instructions": "string (how to install and run)",
  "notes": ["any caveats, TODOs, or known limitations"]
}
```

**System Prompt Directives:**
- Act as a senior software developer implementing a pre-approved architecture
- Generate complete, runnable files — no placeholders, no `# TODO: implement this`
- Follow the language's idiomatic style (PEP 8 for Python, etc.)
- Add inline comments for non-obvious logic
- The README must include: project overview, prerequisites, installation steps, usage examples, and project structure diagram
- Generate one file at a time in a structured loop to avoid context overflow

**Generation Strategy:** The Coder agent generates files sequentially. For each file in the architecture's `project_structure.files`, a sub-call is made with the file's `path`, `responsibility`, and `depends_on` context. Results are accumulated into the final `CodeOutput`.

---

### 5.4 GitHub Push Tool

**Purpose:** Offer the user the option to push the generated project to a new GitHub repository without leaving the app.

**Type:** Deterministic tool node, not a generative AI agent.

**Trigger:** Runs immediately after the Coder agent completes. The pipeline pauses and the user is asked to choose.

**Tool Flow:**
1. Streamlit renders a prompt: Your project is ready. Would you like to push it to GitHub?
2. User selects Yes, push to GitHub or No, just download.
3. If Yes, user provides a repo name, visibility (public/private), and optional description.
4. PyGitHub creates a new repository under the authenticated user account via the GitHub REST API.
5. GitPython initialises a local git repo from the generated files, commits all files, and pushes to the new remote.
6. Streamlit displays a success banner with a clickable link to the new repository URL.
7. A ZIP download button is always available regardless of the GitHub choice.

**Authentication:** The user provides a GitHub Personal Access Token (PAT) with repo scope, entered in the Streamlit sidebar at session start. Stored in st.session_state only and never persisted to disk or logged.

**Error Handling:**

| Scenario | Handling |
|---|---|
| Repo name already exists | Inline error; user prompted to choose a different name |
| Invalid or expired PAT | Inline error with link to GitHub token settings page |
| Network failure during push | Retry once; if still fails, instruct user to download ZIP and push manually |
| User selects No | Skip push; ZIP download remains available |

---

## 6. Human-in-the-Loop (HITL) Checkpoints

### 6.1 Checkpoint Design

Each HITL checkpoint pauses the LangGraph execution using `interrupt_before` on the downstream node. The system surfaces the current agent's output to the user via the UI and waits for one of three actions:

| Action | Description | Graph Behavior |
|---|---|---|
| **Approve** | Output is accepted as-is | Advances to the next agent node |
| **Reject with Feedback** | User provides specific revision instructions | Returns to the current agent node with feedback injected into state |
| **Edit Directly** | User manually edits the JSON/Markdown output | Advances with the user-modified output, skipping re-generation |

### 6.2 Checkpoint #1 — Plan Review

**Trigger:** After Planner agent completes  
**What the user sees:**
- Project name and summary
- Prioritized feature list
- Proposed tech stack
- Identified constraints and open questions

**Common feedback patterns:**
- "Use TypeScript instead of Python"
- "Remove the database layer, keep it stateless"
- "Add an authentication feature to the must-haves"

### 6.3 Checkpoint #2 — Architecture Review

**Trigger:** After Architect agent completes  
**What the user sees:**
- Visual file/folder tree
- Module responsibility descriptions
- Data models
- API contracts (if applicable)
- Key design decisions

**Common feedback patterns:**
- "Split the router into multiple files by domain"
- "Add a dedicated config module"
- "The User model needs a `created_at` timestamp"

---

## 7. Data Flow & State Management

### 7.1 State Persistence

LangGraph's built-in checkpointing (`SqliteSaver` or `PostgresSaver`) is used to persist state at every node transition. This enables:
- Resuming interrupted sessions
- Replaying or rolling back to a prior checkpoint
- Audit trail of all agent outputs and human decisions

### 7.2 Context Passing Rules

| From → To | What is passed |
|---|---|
| User → Planner | Raw prompt only |
| Planner → Architect | Full `PlanOutput` JSON |
| Architect → Coder | Full `PlanOutput` + `ArchitectureOutput` JSON |
| HITL → Any Agent (revision) | Previous output + `human_feedback` string |

The Coder always receives **both** the plan and architecture to ensure generated code is consistent with both high-level goals and structural decisions.

---

## 8. Technical Stack

| Component | Technology | Rationale |
|---|---|---|
| Agent Orchestration | LangGraph (`langgraph`) | Native HITL support, stateful graph execution |
| LLM Backend | Google Gemini (`gemini-2.0-flash`) | 1M-token context window, reliable JSON mode, strong code generation |
| LLM Interface | `langchain-google-genai` | Standard LangChain abstraction over the Gemini API |
| State Persistence | LangGraph `SqliteSaver` (dev) / `PostgresSaver` (prod) | Durable checkpointing |
| Structured Output | Pydantic v2 models | Type-safe, validated agent outputs |
| UI Framework | Streamlit (`streamlit>=1.35`) | Pure-Python interactive UI; HITL controls, file preview, ZIP download |
| GitHub API | `PyGitHub` (`pygithub`) | Repository creation via the GitHub REST API |
| Git Operations | `GitPython` (`gitpython`) | Local repo init, commit, and push |

---

## 9. Output Specification

The final deliverable after Coder completes is a zip archive containing:

```
{project_name}/
├── README.md
├── requirements.txt (or package.json)
├── src/
│   ├── main.py
│   ├── ...
├── tests/         (stubbed test files)
└── .env.example
```

The archive is provided as a downloadable ZIP via the Streamlit UI. If the GitHub Push Tool is used, the same file set is also pushed to a new GitHub repository and the repo URL is displayed in the UI.

---

## 10. Error Handling & Edge Cases

| Scenario | Handling |
|---|---|
| LLM returns malformed JSON | Retry up to 3 times with a stricter prompt; fall back to asking user to re-enter prompt |
| User rejects an agent output more than 3 times | Surface a warning: "This stage has been revised 3 times. Consider restarting with a clearer prompt." |
| User prompt is too vague (< 10 words) | Planner returns an `open_questions` list and pauses for clarification before generating a full plan |
| LLM context window exceeded (large architecture) | Coder generates files in batches, maintaining a rolling summary of previously generated files |
| Session interrupted mid-pipeline | LangGraph checkpoint allows resumption from the last completed node |

---

## 11. Milestones & Phasing

### Phase 1 — Core Pipeline (MVP)
- [ ] Implement `AgentState` TypedDict and Pydantic output models
- [ ] Implement Planner, Architect, Coder agent nodes using `langchain-google-genai`
- [ ] Wire LangGraph `StateGraph` with edges and HITL interrupts
- [ ] Streamlit app with progressive stage rendering and inline approval controls
- [ ] `SqliteSaver` checkpointing for session persistence
- [ ] GitHub Push Tool (PyGitHub + GitPython) with opt-in flow
- [ ] ZIP download always available regardless of GitHub choice

### Phase 2 — UX & Robustness
- [ ] Streaming Gemini output displayed in real-time via `st.write_stream`
- [ ] Direct edit mode at HITL checkpoints (editable JSON in `st.text_area`)
- [ ] Side-by-side diff viewer between original and revised agent output
- [ ] Multi-language project support beyond Python (TypeScript, Go, Rust)

### Phase 3 — Advanced Features
- [ ] Support for uploading existing codebases for context (RAG)
- [ ] Reviewer agent (optional 4th agent that critiques the generated code)
- [ ] GitHub Actions workflow auto-generated and included in the output
- [ ] Support for additional Git providers (GitLab, Bitbucket)

---

## 12. Success Metrics

| Metric | Target |
|---|---|
| Plan approval rate (no revision needed) | > 70% of sessions |
| Architecture approval rate (no revision needed) | > 65% of sessions |
| Average revisions per stage | < 1.5 |
| Generated code passes basic linting | > 90% of files |
| Session completion rate (user reaches final output) | > 80% |
| GitHub push success rate (when attempted) | > 95% |
| Time from prompt to final output (with 0 revisions) | < 3 minutes |

---

## 13. Open Questions

1. **Model tier:** Should the Planner use `gemini-2.0-flash-lite` and reserve `gemini-2.0-flash` for the Coder to reduce cost per session?
2. **Streaming:** Gemini supports streaming via `langchain-google-genai` — should Coder output stream token-by-token into Streamlit in real time?
3. **Auth & deployment:** Is this a single-user local Streamlit tool or a multi-tenant hosted app? Multi-tenant requires isolated `st.session_state` per user and `PostgresSaver`.
4. **GitHub App vs PAT:** Should we replace GitHub PAT auth with a GitHub OAuth App for a smoother hosted deployment experience?
5. **Feedback format:** Should HITL feedback be free-text only, or should we provide structured options (e.g. checkboxes for common changes)?
6. **Cost controls:** Should there be a per-session Gemini token budget limit, configurable in the Streamlit sidebar?

---

*Document maintained by the product team. All decisions subject to revision following technical discovery.*
