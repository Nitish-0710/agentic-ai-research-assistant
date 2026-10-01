# Technical Design Document (TDD)

## Agentic AI Research Assistant: A Multi-Agent Platform for Intelligent Research Writing and Publication Support

**Document Type:** Technical Design Document (TDD)

**Version:** 2.0
**Status:** Draft
**Prepared By:** Team E-05
**Architecture Reference:** SAD v2.0
**AI Specification Reference:** AAS v2.1
**Functional Specification Reference:** FSD v1.1
**Development Approach:** Layered Modular Development with Goal-Driven Agentic Execution

The structure below follows the established TDD v2.0 baseline and incorporates the implementation-level clarifications from the existing TDD material. 

---

# Table of Contents

The TDD will be developed in parts.

### Part 1 — Foundation & Technical Standards

1. Document Purpose
2. Scope
3. TDD Design Principles
4. Technology Stack
5. System Implementation Structure
6. Architecture-to-Code Mapping

### Part 2 — Desktop & Frontend Technical Design

7. Tauri Architecture
8. React Application Structure
9. Workspace UI
10. Frontend State Management
11. Frontend–Backend Communication

### Part 3 — Backend Technical Design

12. FastAPI Architecture
13. API Layer
14. Service Layer
15. Repository Layer
16. Dependency Injection
17. Configuration
18. Error Handling

### Part 4 — Agentic AI Technical Design

19. AI Layer
20. Orchestration Agent
21. Agent Registry
22. Agent Execution Engine
23. Dynamic Planning
24. Dynamic Agent Selection

### Part 5 — Agent Execution & Communication

25. Agent Interface
26. Agent State
27. Context Injection
28. Tool Access
29. Output Validation
30. Agent Communication Protocol

### Part 6 — Adaptive Agentic Workflow

31. Execution Loop
32. Observation
33. Evaluation
34. Replanning
35. Iteration
36. Conditional Execution
37. Parallel Execution
38. Goal Completion

### Part 7 — Project Context & Workspace

39. Project Context Manager
40. Workspace Management
41. File Monitoring
42. Document Parsing
43. Chunking
44. Embeddings
45. Semantic Retrieval

### Part 8 — Memory & Knowledge

46. Project Memory
47. Conversation Memory
48. Context Cache
49. Knowledge Storage
50. Memory Lifecycle

### Part 9 — Database & Data Models

51. PostgreSQL Design
52. Vector Database Design
53. Entity Models
54. Workflow Models
55. Agent Execution Models

### Part 10 — API Specification

56. API Design Principles
57. Workspace APIs
58. Research APIs
59. Workflow APIs
60. Agent Execution APIs

### Part 11 — Security & Reliability

61. Authentication
62. Authorization
63. Workspace Isolation
64. API Security
65. Failure Recovery
66. Data Protection

### Part 12 — Testing & Deployment

67. Testing Strategy
68. Unit Testing
69. Integration Testing
70. Agent Testing
71. Workflow Testing
72. Deployment
73. Development Environment
74. Production/Future Deployment

### Part 13 — Final Technical Traceability

75. PRD → FSD → AAS → SAD → TDD Traceability
76. Architecture Compliance
77. Technical Decisions
78. Final TDD Checklist

---

# Part 1 — Foundation & Technical Standards

# 1. Document Purpose

The **Technical Design Document (TDD)** defines the implementation-level design of the **Agentic AI Research Assistant**.

The TDD translates the architecture defined in **SAD v2.0** into concrete implementation specifications including:

* Software modules
* Classes and interfaces
* Backend services
* APIs
* Data models
* AI agents
* Agent execution mechanisms
* Workflow state
* Context management
* Memory and storage mechanisms
* Error-handling mechanisms
* Testing mechanisms
* Deployment configuration

The TDD serves as the primary technical reference for implementation and ensures consistency across the frontend, backend, AI layer, platform layer, database, and external service integrations. 

The TDD does **not replace** the PRD, FSD, AAS, or SAD. Instead, it translates their requirements and architecture into implementable technical components.

The document hierarchy is:

```text
PRD
 │
 ▼
FSD
 │
 ▼
AAS
 │
 ▼
SAD
 │
 ▼
TDD
 │
 ├── Modules
 ├── Classes
 ├── Interfaces
 ├── APIs
 ├── Data Models
 ├── Agent Execution
 ├── Workflow State
 ├── Storage
 ├── Testing
 └── Deployment
```

---

# 2. Scope

The TDD covers the implementation of all major components defined by the SAD.

The implementation is divided into the following areas.

## 2.1 Desktop Application

The desktop application uses:

* Tauri
* React
* TypeScript

The desktop interface provides:

* Workspace selection
* Workspace exploration
* Research interaction
* AI chat
* Workflow monitoring
* Research artifact display
* User controls

The project synopsis also identifies React as the frontend technology and describes the platform as an integrated research-support system. 

---

## 2.2 Application Layer

The Application Layer uses:

* FastAPI
* Python

It provides:

* REST APIs
* Authentication
* Request validation
* Application services
* Workflow management
* Communication between frontend and AI/platform layers

The application layer acts as the controlled entry point between the user interface and the backend functionality.

---

## 2.3 AI Layer

The AI Layer implements:

* Orchestration Agent
* Specialized research agents
* Agent Registry
* Agent Execution Engine
* Dynamic planning
* Dynamic agent selection
* Context-aware execution
* Result evaluation
* Replanning
* Iterative execution
* Conditional execution
* Parallel execution where appropriate

The AI layer follows the goal-driven execution model defined in the AAS, where specialized agents perform domain-specific tasks while the Orchestration Agent controls workflow-level decisions.

The existing TDD specifically identifies the AI Layer as responsible for dynamic planning, agent selection, evaluation, replanning, and adaptive execution. 

---

## 2.4 Platform Layer

The Platform Layer implements:

* Project Context Manager
* Workspace Services
* Knowledge Services
* Memory Services
* Workflow State Services
* Storage Services
* Background processing

The Platform Layer provides the contextual and persistent infrastructure required by the AI Layer.

AI agents do not directly access the workspace filesystem or underlying storage mechanisms.

---

## 2.5 Data and Storage

The system includes:

* PostgreSQL for relational application data
* Vector storage for semantic retrieval
* Workspace file storage
* Project memory
* Conversation memory
* Workflow state
* Agent execution records

The project synopsis explicitly identifies PostgreSQL and FAISS-based semantic retrieval in its described implementation stack. 

Where the higher-level architecture leaves a provider or implementation choice configurable, the TDD does not unnecessarily hard-code an alternative.

---

## 2.6 External Services

The system integrates with:

* LLM providers
* Academic literature APIs
* Embedding services

Academic research sources identified by the project include:

* Semantic Scholar
* arXiv
* CrossRef
* OpenAlex

The exact external provider implementation may remain configurable where the SAD/AAS does not mandate a specific provider.

---

# 3. TDD Design Principles

The implementation shall follow the principles below.

## 3.1 Layered Architecture

The implementation shall preserve the five-layer architecture:

```text
Presentation Layer
        │
        ▼
Application Layer
        │
        ▼
AI Layer
        │
        ▼
Platform Layer
        │
        ▼
External Services
```

Each layer shall have clearly defined responsibilities and interfaces.

A lower-level implementation detail must not unnecessarily leak into higher-level components.

---

## 3.2 Modular Design

The system shall be implemented as independent modules with clearly defined responsibilities.

Major modules include:

* Frontend modules
* API modules
* Application services
* AI orchestration
* Specialized agents
* Workflow management
* Context management
* Workspace services
* Memory services
* Storage services

This follows the layered modular development approach established by the TDD baseline. 

---

## 3.3 Separation of Responsibilities

Each component shall have a clearly defined responsibility.

For example:

```text
Orchestration Agent
        │
        │ decides what happens next
        ▼
Specialized Agent
        │
        │ performs specialized task
        ▼
Structured Result
```

The Orchestration Agent does not perform specialized research work itself.

Similarly, specialized agents do not independently control the complete workflow.

---

## 3.4 Centralized Workflow Control

Workflow-level decisions shall remain centralized within the Orchestration Agent.

The system shall support:

* Goal recognition
* Initial planning
* Agent selection
* Execution
* Observation
* Evaluation
* Replanning
* Goal completion

The implementation therefore must not reduce the system to a permanently fixed:

```text
Agent A → Agent B → Agent C → Agent D
```

sequence.

---

## 3.5 Goal-Driven Execution

The research objective is the primary driver of workflow execution.

The implementation shall support:

```text
Goal
 ↓
Plan
 ↓
Select
 ↓
Execute
 ↓
Observe
 ↓
Evaluate
 ↓
 ┌───────────────┐
 │ Goal satisfied│
 └───────┬───────┘
         │
    Yes  │  No
         │
      Finish
            \
             Replan
                │
                ▼
             Select
```

The execution path may therefore differ according to the user's objective and the current research state.

---

## 3.6 Shared Workflow State

All workflow nodes shall operate on a consistent execution state.

The state shall preserve information required for:

* Current research goal
* Current task
* Current plan
* Completed tasks
* Pending tasks
* Agent outputs
* Evidence
* Evaluation results
* Iteration information
* Workflow status

The existing TDD baseline specifies shared graph state and checkpointing as core implementation mechanisms. 

---

## 3.7 Context Abstraction

AI agents shall obtain workspace information through the **Project Context Manager** rather than directly accessing files, databases, or internal storage.

```text
AI Agent
   │
   ▼
Context Request
   │
   ▼
Project Context Manager
   │
   ├── Workspace
   ├── Knowledge
   ├── Memory
   └── Retrieval
   │
   ▼
Relevant Context
```

This provides a consistent context-access boundary.

---

## 3.8 Minimum Necessary Context

Agents should receive only the context required for their assigned task.

For example, a Citation Agent normally requires source metadata and document context rather than the entire research workspace.

This reduces:

* Unnecessary token usage
* Irrelevant information
* Context-window pressure
* Processing overhead

---

## 3.9 Structured Agent Communication

Agent communication shall use structured requests and responses.

Conceptually:

```text
AgentRequest
     ↓
Agent Execution
     ↓
AgentResponse
```

Responses should contain structured information such as:

* Status
* Result
* Evidence
* Sources
* Confidence
* Issues
* Recommendations

The recommendation returned by a specialized agent is advisory; workflow control remains with the Orchestration Agent.

---

## 3.10 Output Validation

Agent outputs shall be validated before becoming part of the workflow state.

Validation includes:

* Required fields
* Response completeness
* Format verification
* Duplicate detection where applicable
* Confidence information

If validation fails, the system may request corrected output or retry the operation.

The existing TDD explicitly establishes output validation before results enter graph state. 

---

## 3.11 Checkpointing and Recoverability

The workflow shall periodically preserve execution progress.

Checkpoint information includes:

* Current graph/workflow state
* Completed agents
* Intermediate outputs
* Execution metadata

Checkpointing supports:

* Recovery from interruption
* Debugging
* Preservation of intermediate research results
* Future support for longer-running workflows



---

## 3.12 Controlled Autonomy

Autonomous execution must remain bounded.

The system shall support limits such as:

* Maximum iterations
* Maximum LLM calls
* Maximum external API calls
* Maximum execution time
* User cancellation

The system must not execute indefinitely.

---

## 3.13 Human Oversight

The researcher retains control over the final research content.

The system may assist with:

* Research
* Analysis
* Writing
* Citations
* Publication recommendations
* Reviewer simulation

but final academic decisions and research contributions remain under researcher control. This principle is also explicitly reflected in the project synopsis. 

---

## 3.14 Evidence-Based Processing

Where applicable, generated research claims shall be associated with available sources or evidence.

The implementation should distinguish:

```text
Source-supported finding
        ≠
AI interpretation
        ≠
Suggested research direction
```

This is particularly important for:

* Paper analysis
* Literature reviews
* Research-gap identification
* Academic writing
* Reviewer simulation

---

## 3.15 Configurability

External providers should remain configurable where the architecture permits.

This includes:

* LLM provider
* Embedding provider
* Academic API configuration

Provider-specific implementation details should remain isolated behind appropriate service interfaces.

---

# 4. Technology Stack

The following stack is established by the project documentation and current TDD baseline.

| Layer               | Technology / Standard                       | Role                           |
| ------------------- | ------------------------------------------- | ------------------------------ |
| Desktop Shell       | Tauri                                       | Desktop application container  |
| Frontend            | React                                       | User interface                 |
| Frontend Language   | TypeScript                                  | Frontend implementation        |
| Backend             | FastAPI                                     | API and backend framework      |
| Backend Language    | Python                                      | Backend and AI implementation  |
| Relational Database | PostgreSQL                                  | Persistent structured data     |
| Semantic Retrieval  | FAISS / configured vector storage           | Semantic document retrieval    |
| Agent Workflow      | LangGraph                                   | Goal-driven workflow execution |
| AI                  | LLM providers                               | Reasoning and generation       |
| Embeddings          | Embedding service/model                     | Semantic representation        |
| Academic Sources    | Semantic Scholar, arXiv, CrossRef, OpenAlex | Literature retrieval           |
| API Format          | JSON                                        | Structured API communication   |
| Version Control     | Git                                         | Source control                 |

The project registration material identifies React, FastAPI, Python, PostgreSQL, and related AI technologies as part of the project technology base.  The project synopsis specifically describes PostgreSQL, FAISS, LLMs, and an Agentic AI framework. 

### Technology Decision Rule

The TDD shall distinguish between:

**Established technologies**

and

**Implementation choices that remain configurable.**

Therefore, technologies such as a specific frontend state-management library, CSS framework, or additional utility library shall not be treated as mandatory project architecture unless separately approved.

---

# 5. System Implementation Structure

The implementation shall reflect the five-layer architecture while maintaining clear separation between frontend, application, AI, platform, and external services.

## 5.1 High-Level Project Structure

```text
project-root/
│
├── frontend/
│
├── src-tauri/
│
├── backend/
│
│   ├── app/
│   │   ├── api/
│   │   ├── ai/
│   │   ├── platform/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── database/
│   │   ├── core/
│   │   └── utils/
│   │
│   ├── tests/
│   │
│   └── migrations/
│
└── documentation/
```

The existing TDD baseline defines this layered backend organization, including `api`, `ai`, `platform`, `models`, `schemas`, `repositories`, `services`, `database`, `core`, and `utils`. 

---

## 5.2 Frontend Structure

```text
frontend/
│
├── src/
│   ├── components/
│   ├── pages/
│   ├── layouts/
│   ├── services/
│   ├── hooks/
│   ├── types/
│   └── utils/
│
└── ...
```

The frontend is responsible for presentation and user interaction.

It shall not contain backend business logic or AI workflow decision-making.

---

## 5.3 Tauri Structure

```text
src-tauri/
│
├── src/
├── capabilities/
├── icons/
└── tauri.conf.json
```

Tauri provides the desktop application shell and controlled communication with the frontend.

---

## 5.4 Backend Structure

```text
backend/
│
├── app/
│   │
│   ├── api/
│   │   ├── routes/
│   │   ├── dependencies/
│   │   └── middleware/
│   │
│   ├── ai/
│   │
│   ├── platform/
│   │
│   ├── models/
│   ├── schemas/
│   ├── repositories/
│   ├── services/
│   ├── database/
│   ├── core/
│   └── utils/
│
├── tests/
│
└── migrations/
```

This structure preserves the existing TDD baseline while allowing the updated agentic implementation to remain modular. 

---

## 5.5 AI Layer Structure

The AI implementation is organized as:

```text
backend/app/ai/

├── orchestrator/
│   ├── supervisor.py
│   ├── planner.py
│   ├── router.py
│   ├── evaluator.py
│   ├── replanner.py
│   ├── agent_selector.py
│   ├── validator.py
│   └── registry.py
│
├── agents/
│   ├── base_agent.py
│   ├── literature_search.py
│   ├── paper_analysis.py
│   ├── literature_review.py
│   ├── research_gap.py
│   ├── outline.py
│   ├── writing.py
│   ├── citation.py
│   ├── conference.py
│   ├── journal.py
│   └── reviewer.py
│
├── workflows/
│   ├── graph.py
│   ├── state.py
│   ├── checkpoints.py
│   └── execution.py
│
├── prompts/
│
├── tools/
│
└── utils/
```

The existing TDD establishes the Supervisor + LangGraph approach and maps the specialized agents into this AI package structure. 

### Important implementation interpretation

The **Supervisor** is the implementation-level representation of the Orchestration Agent.

LangGraph provides the workflow execution mechanism.

The supporting components divide responsibilities:

```text
Supervisor
   │
   ├── Planner
   ├── Router / Agent Selector
   ├── Evaluator
   ├── Replanner
   ├── Validator
   └── Registry
        │
        ▼
   LangGraph Workflow
```

This is consistent with the established TDD/AAS mapping. 

---

## 5.6 Platform Layer Structure

```text
backend/app/platform/

├── context_manager/
│   ├── manager.py
│   ├── context_builder.py
│   ├── context_selector.py
│   └── cache.py
│
├── workspace/
│   ├── manager.py
│   ├── file_watcher.py
│   ├── file_access.py
│   └── workspace_service.py
│
├── knowledge/
│   ├── parser.py
│   ├── metadata.py
│   ├── chunking.py
│   ├── embedding.py
│   ├── indexing.py
│   └── retrieval.py
│
├── memory/
│   ├── project_memory.py
│   ├── conversation_memory.py
│   └── cache_manager.py
│
├── workflow/
│   ├── state_service.py
│   ├── task_service.py
│   └── checkpoint_service.py
│
└── storage/
    ├── postgres/
    ├── vector/
    └── files/
```

The platform structure separates context management, workspace management, knowledge processing, memory, workflow state, and storage. 

---

## 5.7 Application Layer Structure

```text
backend/app/api/

├── routes/
│   ├── auth.py
│   ├── workspace.py
│   ├── research.py
│   ├── workflow.py
│   └── agents.py
│
├── dependencies/
│
└── middleware/
```

Application services shall sit between the API layer and the underlying AI/platform components.

The API layer shall not contain the implementation of AI agents.

---

## 5.8 Core and Configuration

```text
backend/app/core/

├── config.py
├── security.py
├── logging.py
└── exceptions.py
```

This layer contains shared backend configuration and cross-cutting mechanisms.

External service credentials and configurable provider settings shall be handled through the configuration mechanism rather than hard-coded into agents.

---

# 6. Architecture-to-Code Mapping

The following mapping establishes the implementation relationship between the SAD architecture and TDD components.

| Architecture Component          | TDD Implementation                                |
| ------------------------------- | ------------------------------------------------- |
| Presentation Layer              | `frontend/` + `src-tauri/`                        |
| Application Layer               | `backend/app/api/` + application services         |
| AI Layer                        | `backend/app/ai/`                                 |
| Platform Layer                  | `backend/app/platform/`                           |
| External Services               | AI/API integration services                       |
| Orchestration Agent             | `ai/orchestrator/` — Supervisor + LangGraph       |
| Agent Registry                  | `ai/orchestrator/registry.py`                     |
| Planning                        | `ai/orchestrator/planner.py`                      |
| Dynamic Routing                 | `ai/orchestrator/router.py` / `agent_selector.py` |
| Result Evaluation               | `ai/orchestrator/evaluator.py`                    |
| Replanning                      | `ai/orchestrator/replanner.py`                    |
| Output Validation               | `ai/orchestrator/validator.py`                    |
| Workflow Execution              | `ai/workflows/execution.py`                       |
| Workflow Graph                  | `ai/workflows/graph.py`                           |
| Workflow State                  | `ai/workflows/state.py`                           |
| Checkpointing                   | `ai/workflows/checkpoints.py`                     |
| Base Agent Interface            | `ai/agents/base_agent.py`                         |
| Literature Search Agent         | `LiteratureSearchAgent`                           |
| Paper Analysis Agent            | `PaperAnalysisAgent`                              |
| Literature Review Agent         | `LiteratureReviewAgent`                           |
| Research Gap Agent              | `ResearchGapAgent`                                |
| Outline Generation Agent        | `OutlineAgent`                                    |
| Academic Writing Agent          | `WritingAgent`                                    |
| Citation Agent                  | `CitationAgent`                                   |
| Conference Recommendation Agent | `ConferenceAgent`                                 |
| Journal Recommendation Agent    | `JournalAgent`                                    |
| Reviewer Simulation Agent       | `ReviewerAgent`                                   |
| Project Context Manager         | `platform/context_manager/`                       |
| Context Retrieval               | `ContextRetrievalService`                         |
| Workspace Management            | `platform/workspace/`                             |
| Knowledge Services              | `platform/knowledge/`                             |
| Project Memory                  | `platform/memory/project_memory.py`               |
| Conversation Memory             | `platform/memory/conversation_memory.py`          |
| Workflow State Services         | `platform/workflow/`                              |
| Relational Storage              | `platform/storage/postgres/`                      |
| Vector Storage                  | `platform/storage/vector/`                        |
| File Storage                    | `platform/storage/files/`                         |

The AAS-to-TDD mapping explicitly establishes the Supervisor + LangGraph implementation for the Orchestration Agent and maps the specialized agents to dedicated implementations. 

---

## 6.1 Architecture Flow

The resulting implementation relationship is:

```text
                    USER
                     │
                     ▼
             Tauri + React
                     │
                     ▼
              FastAPI API
                     │
                     ▼
              Application
               Services
                     │
                     ▼
        ┌────────────────────────┐
        │   AI ORCHESTRATION     │
        │                        │
        │ Supervisor + LangGraph │
        └───────────┬────────────┘
                    │
       ┌────────────┼─────────────┐
       ▼            ▼             ▼
 Knowledge       Writing       Publication
  Agents          Agents          Agents
       │            │             │
       └────────────┼─────────────┘
                    ▼
          Project Context Manager
                    │
       ┌────────────┼────────────┐
       ▼            ▼            ▼
   Workspace     Knowledge     Memory
       │            │            │
       └────────────┼────────────┘
                    ▼
              Storage Layer
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
      PostgreSQL          Vector Storage
```

---

## 6.2 Agent Architecture Mapping

The specialized agents remain mapped one-to-one with their AAS responsibilities:

```text
AAS Agent
     │
     ▼
TDD Implementation
     │
     ▼
Agent Interface
     │
     ▼
Agent Execution Engine
     │
     ▼
LangGraph Workflow
     │
     ▼
Supervisor Evaluation
```

The specialized agents perform the research or publication task; the Supervisor controls the workflow.

---

## 6.3 Workflow Architecture Mapping

The adaptive execution model is implemented as:

```text
Research Goal
      │
      ▼
Supervisor
      │
      ▼
Planner
      │
      ▼
Agent Selector / Router
      │
      ▼
LangGraph Node
      │
      ▼
Specialized Agent
      │
      ▼
Output Validator
      │
      ▼
Workflow State
      │
      ▼
Evaluator
      │
      ├───────────────┐
      │               │
      ▼               ▼
 Goal Complete      Replanner
      │               │
      ▼               ▼
   Finish       Agent Selector
```

The existing implementation specification explicitly describes conditional routing, parallel execution, output validation, checkpointing, and the AI package structure. 

---

## 6.4 Dependency Direction

The implementation shall follow controlled dependency direction:

```text
Presentation
     ↓
Application
     ↓
AI / Platform
     ↓
Infrastructure / External Services
```

The following should be avoided:

```text
Agent → Frontend
Agent → UI component
Agent → Direct filesystem
Agent → Direct database
Agent → Another specialized agent
```

Instead:

```text
Agent
  ↓
Platform Service
  ↓
Context / Storage
```

and:

```text
Agent
  ↓
Supervisor
  ↓
Another Agent
```

## 6.5 Part 1 Implementation Boundary

Part 1 establishes the technical foundation only.

The detailed implementation will be specified in subsequent parts:

| Part        | Technical Area                      |
| ----------- | ----------------------------------- |
| **Part 1**  | Foundation & Technical Standards    |
| **Part 2**  | Desktop & Frontend Technical Design |
| **Part 3**  | Backend Technical Design            |
| **Part 4**  | Agentic AI Technical Design         |
| **Part 5**  | Agent Execution & Communication     |
| **Part 6**  | Adaptive Agentic Workflow           |
| **Part 7**  | Project Context & Workspace         |
| **Part 8**  | Memory & Knowledge                  |
| **Part 9**  | Database & Data Models              |
| **Part 10** | API Specification                   |
| **Part 11** | Security & Reliability              |
| **Part 12** | Testing & Deployment                |
| **Part 13** | Final Technical Traceability        |

This organization matches the established TDD v2.0 structure. 

---

# Part 1 — Final Technical Baseline

The implementation baseline established by Part 1 is therefore:

```text
Architecture
     │
     ▼
Five-Layer System
     │
     ├── Presentation
     ├── Application
     ├── AI
     ├── Platform
     └── External Services
             │
             ▼
      Goal-Driven AI
             │
             ▼
     Supervisor + LangGraph
             │
       ┌─────┼─────┐
       ▼     ▼     ▼
     Plan  Route  Evaluate
       │           │
       └─────┬─────┘
             ▼
          Replan
             │
             ▼
      Specialized Agents
             │
             ▼
     Project Context Manager
             │
       ┌─────┼─────┐
       ▼     ▼     ▼
   Workspace Knowledge Memory
             │
             ▼
      Persistent Storage
```

### Part 1 establishes these decisions

* **Tauri + React + TypeScript** for the desktop presentation layer.
* **FastAPI + Python** for the application/backend layer.
* **Supervisor + LangGraph** for orchestration and adaptive workflow execution.
* **Dedicated specialized agents** for research and publication tasks.
* **Project Context Manager** as the controlled context-access boundary.
* **PostgreSQL** for relational persistence.
* **Vector storage/FAISS-based semantic retrieval** as supported by the project baseline.
* **Structured workflow state and checkpointing** for recoverable execution.
* **Configurable external AI and academic services** where provider choice is not otherwise fixed.
* **Layered modular implementation** with clear dependency boundaries.
* **Goal-driven, adaptive execution** rather than a permanently fixed agent sequence.

These decisions remain consistent with the current TDD baseline, the project technology description, and the established AAS implementation mapping.   

**Part 1 is now the corrected foundation for Parts 2–13.**

---

# Part 2 — Desktop & Frontend Technical Design

This section defines the implementation design of the desktop application and React frontend. It follows the established architecture in which the **Presentation Layer** is implemented using **Tauri + React + TypeScript**, while AI reasoning, orchestration, business logic, and database operations remain outside the frontend. 

---

# 7. Tauri Architecture

## 7.1 Overview

The desktop application is implemented using:

* **Tauri** for the native desktop runtime.
* **React** for the user interface.
* **TypeScript** for frontend implementation.

Tauri provides controlled access to native desktop capabilities, particularly the user's authorized research workspace. React is responsible for rendering and user interaction. 

The high-level structure is:

```text id="t1auri"
┌─────────────────────────────────────────────┐
│              Tauri Desktop App              │
│                                             │
│  ┌───────────────────────────────────────┐  │
│  │          React + TypeScript           │  │
│  │                                       │  │
│  │ Dashboard                             │  │
│  │ Workspace Explorer                    │  │
│  │ Literature Search                     │  │
│  │ AI Chat                               │  │
│  │ Research Editor                       │  │
│  │ Reviewer Panel                        │  │
│  │ Workflow Monitor                      │  │
│  └──────────────────┬────────────────────┘  │
│                     │                       │
│              Tauri IPC / API                │
│                     │                       │
│  ┌──────────────────▼────────────────────┐  │
│  │          Tauri Native Runtime         │  │
│  │                                       │  │
│  │ File Access                           │  │
│  │ Folder Selection                      │  │
│  │ File Watching                         │  │
│  │ Desktop Integration                   │  │
│  └──────────────────┬────────────────────┘  │
└─────────────────────┼───────────────────────┘
                      │
                      ▼
                FastAPI Backend
```

The Tauri runtime is therefore a **desktop capability boundary**, not an AI execution layer.

---

## 7.2 Tauri Responsibilities

Tauri is responsible for desktop-specific operations including:

* Launching the desktop application.
* Opening workspace folders.
* Providing controlled filesystem access.
* Receiving filesystem events.
* Communicating with the React frontend.
* Managing the desktop application lifecycle.
* Providing desktop-level permissions.

These responsibilities are explicitly defined in the existing TDD baseline. 

---

## 7.3 Tauri Non-Responsibilities

Tauri shall **not** contain:

* AI reasoning.
* Agent orchestration.
* Research business logic.
* LLM prompt logic.
* Database business logic.

These responsibilities belong to the backend and AI/platform layers.

This maintains the architectural boundary between the Presentation Layer and the Application/AI/Platform Layers.

---

## 7.4 Tauri–React Communication

When a native desktop operation is required, the React application communicates with the Tauri runtime.

Example:

```text id="8p3k2c"
User clicks "Open Workspace"
              │
              ▼
        React Component
              │
              ▼
         Tauri Command
              │
              ▼
       Native Folder Picker
              │
              ▼
        Selected Folder
              │
              ▼
         React State
              │
              ▼
          FastAPI
```

This allows the frontend to request native functionality without embedding native filesystem logic inside React components. 

---

## 7.5 Workspace Selection

The workspace selection flow is:

```text id="w5r6k1"
User
 │
 ▼
Open Workspace
 │
 ▼
Tauri Folder Picker
 │
 ▼
Selected Directory
 │
 ▼
Validate Directory
 │
 ▼
Create / Open Workspace
 │
 ▼
FastAPI
 │
 ▼
Workspace Registration
```

The selected workspace becomes the primary project context boundary.

---

## 7.6 Workspace Permission Boundary

The application must not assume that the AI can access every file on the user's machine.

Only the explicitly authorized workspace is available to the research platform.

```text id="a7q2x8"
User Machine
│
├── Personal Files
├── Downloads
├── Other Projects
│
└── Research Workspace ◄── Authorized
           │
           ▼
       Platform Context
           │
           ▼
        AI Agents
```

This boundary is important because the platform processes potentially sensitive research materials.

---

# 8. React Application Structure

## 8.1 Frontend Responsibilities

The React frontend is responsible for:

* Rendering the user interface.
* Managing user interactions.
* Displaying research artifacts.
* Managing application state.
* Displaying AI results.
* Providing workspace navigation.
* Displaying workflow status.
* Displaying errors.
* Providing user controls.

The frontend contains **no core AI reasoning or workflow orchestration logic**. 

---

## 8.2 Frontend Architecture

The React application is organized into:

```text id="r3a7t9"
                    Frontend
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   Components      State Store     API Services
        │              │              │
        └──────────────┼──────────────┘
                       ▼
                  React Router
                       │
                       ▼
                 Tauri Desktop
```

The frontend therefore separates:

* UI rendering.
* Application state.
* Backend communication.
* Navigation.

---

## 8.3 Frontend Directory Structure

```text id="f6r1x2"
frontend/

├── src/

├── components/
│   ├── common/
│   ├── workspace/
│   ├── research/
│   ├── literature/
│   ├── writing/
│   ├── reviewer/
│   ├── workflow/
│   └── settings/

├── pages/
│   ├── Dashboard/
│   ├── Workspace/
│   ├── Literature/
│   ├── Writing/
│   ├── Reviewer/
│   └── Settings/

├── services/
│   ├── api.ts
│   ├── workspace.ts
│   ├── research.ts
│   └── auth.ts

├── stores/
│   ├── workspaceStore.ts
│   ├── chatStore.ts
│   ├── userStore.ts
│   └── settingsStore.ts

├── hooks/

├── types/

├── utils/

└── assets/
```

This structure follows the established frontend design in the base TDD. 

---

## 8.4 Common Components

The `common/` module contains reusable interface components such as:

* Buttons.
* Inputs.
* Modals.
* Dialogs.
* Loading indicators.
* Error messages.
* Status indicators.
* Tables.
* Tabs.
* Dropdowns.
* Notifications.

Common components should remain generic and should not contain research-specific business logic.

---

## 8.5 Functional Component Modules

### Workspace

```text id="x2v7q5"
workspace/
├── WorkspaceSelector
├── WorkspaceExplorer
├── FileTree
├── FileStatus
├── IndexingStatus
└── WorkspaceSettings
```

### Research

```text id="n8c4k1"
research/
├── ResearchInput
├── ResearchChat
├── AgentStatus
├── ResearchResult
└── EvidencePanel
```

### Literature

```text id="j5m3x8"
literature/
├── SearchPanel
├── SearchResults
├── PaperCard
├── PaperViewer
└── PaperMetadata
```

### Writing

```text id="q4r7v2"
writing/
├── ResearchEditor
├── WritingAssistant
└── CitationPanel
```

### Reviewer

```text id="p9x1c6"
reviewer/
├── ReviewerPanel
├── ReviewScore
├── ReviewCategory
└── ReviewSuggestions
```

### Workflow

```text id="m3k8t5"
workflow/
├── WorkflowMonitor
├── TaskStatus
├── AgentStatus
└── WorkflowTimeline
```

---

# 9. Workspace UI

## 9.1 Workspace UI Purpose

The Workspace UI provides the researcher with a visual representation of the active research project.

It allows the user to:

* Select a workspace.
* Browse files.
* View indexing status.
* Navigate research materials.
* Observe project activity.
* Access research functionality within the workspace.

The workspace is the primary project context boundary.

---

## 9.2 Workspace Layout

A conceptual layout is:

```text id="b4w8m1"
┌─────────────────────────────────────────────────────────┐
│                    Application Header                   │
├────────────────┬────────────────────────────────────────┤
│                │                                        │
│ Workspace      │           Main Research Area           │
│ Explorer       │                                        │
│                │                                        │
│ papers/        │   AI Chat / Literature / Editor        │
│ notes/         │                                        │
│ code/          │                                        │
│ outputs/       │                                        │
│                │                                        │
├────────────────┴────────────────────────────────────────┤
│              Workflow / Agent Status                    │
└─────────────────────────────────────────────────────────┘
```

The exact visual styling can evolve without changing the architecture.

---

## 9.3 Workspace Explorer

The Workspace Explorer displays the authorized workspace hierarchy.

Example:

```text id="k8q2z6"
Research Workspace
│
├── papers/
│   ├── paper1.pdf
│   └── paper2.pdf
│
├── notes/
│   └── notes.md
│
├── code/
│   └── experiment.py
│
└── outputs/
```

The Explorer is responsible for presentation and user navigation.

It does not directly perform document parsing or indexing.

---

## 9.4 File Status

The UI should display the state of workspace files where available.

Example:

```text id="w9n3f5"
paper1.pdf       ✓ Indexed
paper2.pdf       ⟳ Indexing
notes.md         ✓ Indexed
experiment.py    ⚠ Unsupported
```

The actual indexing operation remains a platform/backend responsibility.

---

## 9.5 Workspace Status

The workspace UI can display an aggregate status such as:

```text id="c2m7x4"
Workspace: Federated Learning Research

Files: 24
Indexed: 21
Processing: 2
Errors: 1
```

This allows the user to understand whether project context is ready for AI operations.

---

## 9.6 Research Interaction

The workspace provides access to the research interface.

Example:

```text id="v7q1m8"
Research Goal

"Identify research gaps in privacy-preserving
federated learning for healthcare."

              [Start Research]
```

The frontend sends the research request to the backend.

It does not determine which agents should execute.

---

## 9.7 Workflow Monitoring

The UI can display high-level execution information:

```text id="x5p8r2"
Research Workflow

Goal:
Identify research gaps

Current:
Literature Search Agent

Completed:
✓ Initial Search
✓ Paper Analysis

Running:
⟳ Additional Literature Search

Next:
Determined by Orchestrator
```

The final line is important because the workflow is adaptive.

The frontend displays the current execution state but does not control the agentic decision-making process.

---

## 9.8 AI Result Display

Research results should display available evidence and source information.

Example:

```text id="z4m6n1"
Research Gap

Limited evaluation of privacy-preserving
methods in real-world healthcare datasets.

Evidence:
• Paper A — Page 7
• Paper B — Page 11

Confidence:
Medium
```

This supports the project's requirement for explainable and context-aware assistance.

---

# 10. Frontend State Management

## 10.1 State Management Principle

The frontend uses centralized state management for application-level state.

The existing TDD defines global state including:

* Active Workspace.
* Current User.
* Chat History.
* AI Responses.
* Application Settings.
* Theme.
* Authentication Status.

Each page maintains only its local UI state where appropriate. 

---

## 10.2 State Categories

Frontend state can be divided into:

```text id="h8v3p1"
Frontend State
│
├── User State
├── Workspace State
├── Research / Chat State
├── Workflow State
├── Settings State
└── Local UI State
```

---

## 10.3 Workspace State

The Workspace Store manages information such as:

```text id="r2x7m5"
activeWorkspace
workspaceName
workspacePath
workspaceStatus
files
indexingStatus
```

The actual workspace data originates from Tauri/backend operations rather than being invented by the frontend.

---

## 10.4 User State

The User Store manages:

```text id="p5k9c2"
currentUser
authenticationStatus
sessionInformation
```

Authentication details are handled through the backend security layer.

---

## 10.5 Chat State

The Chat Store manages:

```text id="y7m3q8"
messages
activeConversation
pendingRequest
AIResponses
errorState
```

The store manages presentation state; AI reasoning remains on the backend.

---

## 10.6 Settings State

The Settings Store manages application preferences such as:

```text id="n4v6t1"
theme
applicationPreferences
userInterfacePreferences
```

Settings that require persistent storage should be synchronized with the backend or appropriate desktop storage mechanism.

---

## 10.7 Workflow State

The frontend may maintain a representation of the current workflow:

```text id="c8r2m7"
workflowId
status
currentTask
currentAgent
completedTasks
progress
error
```

This is a **view of backend workflow state**, not the authoritative workflow state.

The authoritative execution state remains in the backend workflow runtime.

---

## 10.8 State Flow

The established frontend state flow is:

```text id="j5q9v3"
User Action
     │
     ▼
React Component
     │
     ▼
State Store
     │
     ▼
API Service
     │
     ▼
FastAPI Backend
     │
     ▼
Response
     │
     ▼
State Store
     │
     ▼
React UI
```

This keeps the UI synchronized with backend operations. 

---

## 10.9 Local UI State

Local component state may be used for temporary UI information such as:

* Modal visibility.
* Input field values.
* Selected tabs.
* Temporary filters.
* Loading indicators local to a component.

Such state should not be promoted to global state unless required by multiple components.

---

# 11. Frontend–Backend Communication

## 11.1 Communication Principle

The React frontend communicates with the backend through **REST APIs**.

The frontend does not communicate directly with:

* PostgreSQL.
* Vector storage.
* LLM providers.
* Academic APIs.
* Internal AI agents.

The existing frontend specification explicitly states that backend communication is through REST APIs and that no frontend component communicates directly with databases or AI services. 

---

## 11.2 Communication Architecture

```text id="f7x3k9"
React Component
      │
      ▼
API Service
      │
      ▼
FastAPI Endpoint
      │
      ▼
Application Service
      │
      ├── AI Runtime
      ├── Context Manager
      ├── Workspace Service
      └── Repository
```

---

## 11.3 API Service Layer

Frontend API calls should be centralized in service modules.

Example:

```text id="w4m8q2"
services/

├── api.ts
├── workspace.ts
├── research.ts
└── auth.ts
```

`api.ts` provides the common HTTP communication mechanism.

Feature-specific services expose higher-level operations.

---

## 11.4 Workspace Communication

Example:

```text id="e9q5t3"
React
 │
 ▼
workspace.ts
 │
 ▼
POST /workspaces
 │
 ▼
FastAPI
 │
 ▼
WorkspaceService
 │
 ▼
WorkspaceRepository
 │
 ▼
PostgreSQL
```

For native folder selection:

```text id="z6k2r4"
React
 │
 ▼
Tauri Command
 │
 ▼
Native Folder Picker
 │
 ▼
Selected Path
 │
 ▼
React
 │
 ▼
FastAPI
```

---

## 11.5 Research Request Communication

A research request follows:

```text id="q8v3m7"
Research UI
    │
    ▼
research.ts
    │
    ▼
FastAPI Research Endpoint
    │
    ▼
Research / Workflow Service
    │
    ▼
Orchestration Agent
    │
    ▼
Agentic Workflow
```

The frontend does not select the specialized agents.

---

## 11.6 Workflow Status Communication

The backend is authoritative for workflow state.

The frontend requests or receives workflow status and updates the UI accordingly.

```text id="m2p7x5"
Backend Workflow Runtime
          │
          ▼
Workflow State
          │
          ▼
API / Status Updates
          │
          ▼
Frontend State Store
          │
          ▼
Workflow Monitor
```

---

## 11.7 Request Validation

The frontend should perform basic input validation for user experience.

The backend remains responsible for authoritative validation.

For example:

```text id="r5n8c1"
Frontend Validation
       │
       ▼
User-friendly feedback
       │
       ▼
Backend Validation
       │
       ▼
Authoritative acceptance/rejection
```

Frontend validation must never be treated as a security boundary.

---

## 11.8 Authentication Communication

Authentication requests are handled through the backend API.

The frontend:

* Sends authentication requests.
* Stores only the required session/authentication state.
* Includes authentication information with protected requests.
* Handles authentication failures.

The backend remains responsible for authentication and authorization decisions.

---

## 11.9 Error Handling

The frontend must gracefully handle:

* API failures.
* Authentication errors.
* Network interruptions.
* Empty search results.
* Invalid input.
* Backend processing failures.

Users should receive descriptive messages rather than raw exception details. 

Example:

```text id="v6m3q8"
Backend Error
     │
     ▼
API Service
     │
     ▼
Error Normalization
     │
     ▼
State Store
     │
     ▼
UI Error Message
```

---

## 11.10 Communication Boundary

The final frontend communication model is:

```text id="k7p4x1"
                    React UI
                       │
             ┌─────────┴─────────┐
             ▼                   ▼
        Tauri IPC            REST API
             │                   │
             ▼                   ▼
      Native Operations      FastAPI
                                 │
                  ┌──────────────┼──────────────┐
                  ▼              ▼              ▼
                 AI          Platform       Database
```

Tauri is used for controlled native desktop capabilities, particularly workspace interaction, while FastAPI is the backend communication boundary for application functionality.

# Part 2 — Technical Design Summary

The desktop and frontend implementation therefore follows:

```text id="p3x8m2"
                    Tauri Desktop
                         │
                         ▼
                 React + TypeScript
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   Components       State Stores      API Services
        │                │                │
        └────────────────┼────────────────┘
                         ▼
                    Tauri / REST
                         │
                         ▼
                    FastAPI
                         │
                         ▼
                 Backend Services
```

The key implementation boundaries are:

1. **Tauri handles native desktop capabilities.**
2. **React handles presentation and user interaction.**
3. **Frontend state stores manage UI/application state.**
4. **API services handle backend communication.**
5. **FastAPI remains the backend boundary.**
6. **AI reasoning and orchestration remain entirely outside the frontend.**
7. **The authorized workspace is the filesystem boundary available to the platform.**
8. **The backend remains authoritative for workflow state and business logic.**

These decisions preserve the architecture already established in the base TDD and SAD rather than introducing a new frontend architecture.  

**Part 2 — Desktop & Frontend Technical Design is complete.**

---

# Part 3 — Backend Technical Design

This part defines the implementation-level design of the backend for the **Agentic AI Research Assistant**. It follows the approved five-layer architecture and the existing backend baseline: **FastAPI → API Layer → Service Layer → AI/Platform Layer → Repository Layer → Database**. The backend is responsible for request processing, AI orchestration, platform services, database interaction, external API communication, security, and workflow execution. 

---

# 12. FastAPI Architecture

## 12.1 Overview

The backend is implemented using **FastAPI and Python**.

FastAPI acts as the application-layer entry point between the Tauri/React client and the internal application, AI, platform, and persistence components.

The backend architecture is:

```text
                    Tauri + React
                         │
                         │ REST API
                         ▼
                ┌─────────────────┐
                │    FastAPI      │
                │  API / Routes   │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Service Layer   │
                └────────┬────────┘
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
        ┌───────────┐        ┌────────────┐
        │  AI Layer │        │  Platform  │
        │           │        │   Layer    │
        └─────┬─────┘        └──────┬─────┘
              │                     │
              └──────────┬──────────┘
                         ▼
                ┌─────────────────┐
                │ Repository Layer│
                └────────┬────────┘
                         ▼
                    PostgreSQL
```

The backend **does not replace the Orchestration Agent**. FastAPI determines how an application operation is exposed; the Service Layer determines which application operation is being requested; the Orchestration Agent determines what should happen next during an agentic workflow. 

---

## 12.2 Backend Responsibilities

The FastAPI backend is responsible for:

* Receiving client requests.
* Request validation.
* Authentication.
* Authorization integration.
* Routing requests.
* Application-level coordination.
* Workspace operations.
* Research request handling.
* Workflow creation and control.
* Agent execution requests.
* Communication with AI and Platform layers.
* Database interaction through repositories.
* External API communication through controlled services/tools.
* Error handling.
* Response serialization.

The backend therefore provides the controlled application boundary for the desktop client.

---

## 12.3 FastAPI Project Structure

The backend follows the established modular structure:

```text
backend/app/

├── main.py
│
├── api/
│   ├── routes/
│   │   ├── auth.py
│   │   ├── workspaces.py
│   │   ├── research.py
│   │   ├── workflows.py
│   │   └── health.py
│   │
│   ├── dependencies/
│   │   ├── auth.py
│   │   ├── database.py
│   │   └── services.py
│   │
│   └── middleware/
│
├── services/
│   ├── workspace_service.py
│   ├── research_service.py
│   ├── workflow_service.py
│   └── auth_service.py
│
├── ai/
│
├── platform/
│
├── models/
├── schemas/
├── repositories/
├── database/
├── core/
└── utils/
```

This structure is explicitly established in the existing TDD baseline. 

---

## 12.4 Application Entry Point

`main.py` is responsible for creating and configuring the FastAPI application.

Conceptually:

```text
FastAPI Application
        │
        ├── Middleware
        ├── Exception Handlers
        ├── API Routers
        ├── Authentication
        └── Startup / Shutdown
```

The entry point should remain lightweight.

Business logic must not be placed directly inside `main.py`.

---

## 12.5 Application Startup

At startup, the backend initializes required infrastructure such as:

* Application configuration.
* Database connectivity.
* Repository dependencies.
* Authentication configuration.
* AI service configuration.
* External service configuration.
* Logging.
* API routes.

The exact startup implementation should remain modular so that individual services can be tested independently.

---

## 12.6 Application Shutdown

The application shutdown process should release resources such as:

* Database connections.
* Active service resources.
* External client connections.
* Background resources where applicable.

The shutdown process must not corrupt persisted workflow state.

---

# 13. API Layer

## 13.1 Purpose

The API Layer exposes application functionality to the Tauri/React client.

Its responsibilities are:

* Receive requests.
* Validate input.
* Authenticate users.
* Apply authorization dependencies.
* Route requests.
* Call appropriate services.
* Serialize responses.
* Translate known application errors into HTTP responses.

The API Layer **must not contain business logic**. 

---

## 13.2 API Route Organization

The API is organized into functional route groups:

```text
/api/v1/

├── /auth
├── /workspaces
├── /research
├── /workflows
└── /health
```

The existing TDD baseline defines these route groups and recommends versioned API paths. 

---

## 13.3 API Versioning

API routes should use:

```text
/api/v1/
```

Examples:

```text
/api/v1/workspaces
/api/v1/research
/api/v1/workflows
```

Versioning allows future API changes without immediately breaking existing clients.

---

## 13.4 Request Processing

The API request flow is:

```text
Client Request
      │
      ▼
API Route
      │
      ▼
Authentication
      │
      ▼
Request Validation
      │
      ▼
Service Layer
      │
      ▼
AI / Platform Layer
      │
      ▼
Repository Layer
      │
      ▼
Database
      │
      ▼
Response
```

This request lifecycle is defined in the existing backend TDD material. 

---

## 13.5 Request Schemas

API input should be represented using typed request schemas.

Conceptually:

```python
class ResearchRequest:
    workspace_id: UUID
    research_goal: str
```

The schema layer is responsible for structural validation.

Business-level validation remains the responsibility of the Service Layer.

---

## 13.6 Response Schemas

Responses should use explicit schemas rather than returning arbitrary internal objects.

Example:

```python
class ResearchResponse:
    workflow_id: UUID
    status: str
    message: str
```

For research results, the response can additionally contain:

* Result data.
* Evidence.
* Sources.
* Workflow status.
* Relevant metadata.

---

## 13.7 Workspace Routes

The Workspace API manages research workspaces.

Conceptual endpoints:

```text
POST   /api/v1/workspaces
GET    /api/v1/workspaces
GET    /api/v1/workspaces/{workspace_id}
DELETE /api/v1/workspaces/{workspace_id}

POST   /api/v1/workspaces/{workspace_id}/index
GET    /api/v1/workspaces/{workspace_id}/index/status
```

These endpoints expose workspace operations but delegate actual workspace logic to `WorkspaceService`. 

---

## 13.8 Research Routes

The Research API accepts a **research goal** and initiates the appropriate application workflow.

Conceptually:

```text
POST /api/v1/research
```

Request:

```text
Research Goal
Workspace ID
Optional user-provided context
```

Processing:

```text
Research API
     │
     ▼
ResearchService
     │
     ▼
WorkflowService
     │
     ▼
Orchestration Agent
```

The API does not decide which specialized agent should execute the request.

---

## 13.9 Workflow Routes

Workflow APIs provide access to workflow state.

Conceptual endpoints:

```text
GET    /api/v1/workflows/{workflow_id}
POST   /api/v1/workflows/{workflow_id}/pause
POST   /api/v1/workflows/{workflow_id}/resume
POST   /api/v1/workflows/{workflow_id}/cancel
```

The backend workflow state remains authoritative.

---

## 13.10 Health Route

A health endpoint is provided for application/service availability checks.

Example:

```text
GET /api/v1/health
```

The endpoint should report application-level availability without exposing sensitive infrastructure information.

---

# 14. Service Layer

## 14.1 Purpose

The Service Layer contains application business logic.

It acts as the bridge between API routes and the AI/Platform/Repository layers.

The established backend design requires every API endpoint to delegate its operation to the appropriate service. 

---

## 14.2 Service Responsibilities

Services may coordinate:

* Workspace operations.
* Research workflows.
* AI orchestration.
* Citation-related operations.
* Export management where applicable.
* User management.
* Authentication operations.
* Workflow management.

---

## 14.3 Core Services

The initial backend service structure includes:

```text
services/

├── workspace_service.py
├── research_service.py
├── workflow_service.py
└── auth_service.py
```

Additional services may be introduced where a clearly separate application responsibility exists.

---

## 14.4 Workspace Service

`WorkspaceService` manages workspace-level application operations.

Responsibilities include:

* Creating a workspace registration.
* Retrieving workspace information.
* Validating workspace ownership/access.
* Initiating indexing.
* Retrieving indexing status.
* Coordinating workspace deletion.

Conceptually:

```text
Workspace API
      │
      ▼
WorkspaceService
      │
      ├── WorkspaceRepository
      └── Platform Workspace Services
```

---

## 14.5 Research Service

`ResearchService` handles research requests.

Responsibilities include:

* Validating research requests.
* Associating the request with a workspace.
* Creating a research workflow.
* Passing the research goal to the workflow/orchestration system.
* Returning workflow information to the API layer.

It does not implement the internal reasoning of the research agents.

---

## 14.6 Workflow Service

`WorkflowService` manages application-level workflow operations.

Responsibilities include:

* Creating workflows.
* Retrieving workflow state.
* Starting execution.
* Pausing workflows.
* Resuming workflows.
* Cancelling workflows.
* Retrieving execution status.

The actual adaptive agentic decision-making remains within the AI orchestration/runtime layer.

---

## 14.7 Authentication Service

`AuthService` handles application authentication operations.

Responsibilities include:

* User authentication.
* Session/token handling according to the selected authentication mechanism.
* Authentication-related validation.
* User identity retrieval.

Authorization decisions are applied through API dependencies and application services.

---

## 14.8 Service-to-AI Boundary

The Service Layer invokes the AI Layer rather than implementing agent logic.

```text
ResearchService
      │
      ▼
WorkflowService
      │
      ▼
Orchestration Agent
      │
      ▼
Specialized Agents
```

This preserves the distinction:

```text
FastAPI
→ How is the application operation exposed?

Service
→ What application operation is requested?

Orchestrator
→ What should happen next?

Specialized Agent
→ How should the assigned task be performed?
```

This separation is explicitly defined in the backend baseline. 

---

# 15. Repository Layer

## 15.1 Purpose

The Repository Layer abstracts persistent database access from application business logic.

Repositories are responsible for:

* CRUD operations.
* Query execution.
* Transaction handling.
* Entity persistence.
* Entity retrieval.

Repositories **must not contain business logic**. 

---

## 15.2 Repository Structure

Conceptually:

```text
repositories/

├── user_repository.py
├── workspace_repository.py
├── workflow_repository.py
├── task_repository.py
├── agent_execution_repository.py
└── memory_repository.py
```

The exact repository list will expand with the data models defined in Part 9.

---

## 15.3 Repository Pattern

The standard interaction is:

```text
WorkspaceService
      │
      ▼
WorkspaceRepository
      │
      ▼
PostgreSQL
```

This isolates SQL/database implementation details from application services. 

---

## 15.4 Repository Responsibilities

A repository may perform:

```text
Create
Read
Update
Delete
Query
Transaction
```

Example:

```python
class WorkspaceRepository:

    def create(...):
        ...

    def get_by_id(...):
        ...

    def list_for_user(...):
        ...

    def delete(...):
        ...
```

The repository should return domain/application data rather than making workflow decisions.

---

## 15.5 Repository and Transactions

Operations involving multiple related records should use appropriate database transactions.

For example, workspace deletion may require coordinated removal of:

```text
Workspace
   │
   ├── PostgreSQL Records
   ├── Vector Entries
   ├── Cached Context
   └── Workspace Registration
```

The existing data design requires coordinated deletion while ensuring that deleting a workspace registration does not silently delete the user's original local research files. 

---

# 16. Dependency Injection

## 16.1 Purpose

FastAPI dependency injection is used throughout the backend.

The purpose is to prevent services and routes from constructing infrastructure dependencies directly.

This provides:

* Loose coupling.
* Easier testing.
* Better maintainability.
* Replaceable implementations.

These benefits are established in the backend design baseline. 

---

## 16.2 Injected Components

The backend may inject:

* Database Session.
* Authentication Service.
* Workspace Service.
* Context Manager.
* AI Services.
* Configuration.

---

## 16.3 Dependency Flow

```text
FastAPI Route
      │
      ▼
Dependency Provider
      │
      ├── Database Session
      ├── Auth Service
      ├── Workspace Service
      ├── Context Manager
      └── AI Services
      │
      ▼
Route Handler
      │
      ▼
Application Service
```

---

## 16.4 Database Dependency

A database session should be supplied to routes/services through dependency injection rather than creating a new database connection manually inside each service.

Conceptually:

```python
def get_db():
    session = create_session()

    try:
        yield session
    finally:
        session.close()
```

The exact implementation is finalized with the database design in Part 9.

---

## 16.5 Authentication Dependency

Protected routes use an authentication dependency.

```text
Request
  │
  ▼
Authentication Dependency
  │
  ├── Valid → Continue
  └── Invalid → HTTP 401
```

Authorization checks may then determine whether the authenticated user has permission to access the requested resource.

---

## 16.6 Service Dependencies

A route should obtain services through dependencies rather than instantiate them directly.

Avoid:

```python
service = WorkspaceService()
```

inside route handlers.

Prefer:

```text
Route
 ↓
Injected WorkspaceService
 ↓
Repository / Platform
```

This makes unit and integration testing easier.

---

## 16.7 Test Dependency Overrides

Dependency injection also allows test implementations to replace production dependencies.

For example:

```text
Production:
WorkspaceService → PostgreSQL

Test:
WorkspaceService → Test Repository
```

This prevents tests from unnecessarily depending on production infrastructure.

---

# 17. Configuration

## 17.1 Purpose

Application configuration is centralized.

The configuration system provides runtime values required by:

* Database.
* Authentication.
* LLM providers.
* Academic APIs.
* Logging.
* Embedding models.
* Workspace paths.

These configuration categories are explicitly defined in the backend baseline. 

---

## 17.2 Configuration Structure

Conceptually:

```text
backend/app/core/

├── config.py
├── security.py
├── logging.py
└── exceptions.py
```

`config.py` provides application configuration to the rest of the backend through dependency injection.

---

## 17.3 Environment Configuration

Configuration values should be supplied through environment variables or environment-specific configuration.

Examples:

```text
DATABASE_URL
AUTH_SECRET
LLM_PROVIDER
LLM_API_KEY
EMBEDDING_MODEL
ACADEMIC_API_KEYS
WORKSPACE_ROOT
LOG_LEVEL
```

Actual names may be standardized during implementation.

---

## 17.4 Secrets

Sensitive values such as:

* API keys.
* Authentication secrets.
* Database credentials.

must not be hard-coded into source code.

The database design also explicitly requires database credentials to be stored through environment configuration. 

---

## 17.5 Provider Configuration

The architecture allows configurable AI providers.

The configuration should therefore separate:

```text
LLM Provider
LLM Model
API Credentials
Runtime Parameters
```

from agent implementation code.

The same principle applies to academic APIs and embedding providers.

---

## 17.6 Environment Separation

The system should support separate configurations for:

```text
Development
Testing
Production / Future Deployment
```

At minimum, development and test configurations must not use production credentials or production data.

---

## 17.7 Configuration Injection

Services should receive configuration through dependency injection rather than reading environment variables throughout the application.

```text
Environment
    │
    ▼
Configuration Loader
    │
    ▼
Application Configuration
    │
    ▼
Dependency Injection
    │
    ▼
Services
```

This centralizes configuration behavior.

---

# 18. Error Handling

## 18.1 Purpose

The backend uses centralized exception handling so that errors are:

* Consistently classified.
* Logged.
* Converted into appropriate HTTP responses.
* Presented safely to the frontend.

The existing backend baseline explicitly defines centralized exception handling and standard HTTP status mappings. 

---

## 18.2 Exception Categories

The initial categories are:

| Exception             |     HTTP Response | Handling                                                         |
| --------------------- | ----------------: | ---------------------------------------------------------------- |
| Validation Error      |               400 | Return validation details                                        |
| Authentication Error  |               401 | Reject unauthenticated request                                   |
| Authorization Error   |               403 | Reject unauthorized operation                                    |
| Resource Not Found    |               404 | Return resource-not-found response                               |
| Internal Server Error |               500 | Log and return safe generic response                             |
| External API Failure  | Service-dependent | Retry where appropriate and return partial results when possible |

These mappings are directly established in the existing TDD baseline. 

---

## 18.3 Exception Flow

```text
Exception
    │
    ▼
Service / Repository / AI Layer
    │
    ▼
Central Exception Handler
    │
    ├── Log Error
    │
    ├── Classify Error
    │
    ├── Determine HTTP Status
    │
    └── Create Safe Response
             │
             ▼
           Client
```

---

## 18.4 Validation Errors

Invalid request data should produce a structured validation response.

Example:

```text
HTTP 400

{
    "error": "VALIDATION_ERROR",
    "message": "Invalid research request",
    "details": [...]
}
```

Internal implementation details should not be exposed unnecessarily.

---

## 18.5 Authentication Errors

Unauthenticated requests should return:

```text
HTTP 401
```

The response should not expose sensitive authentication information.

---

## 18.6 Authorization Errors

A user who is authenticated but lacks permission should receive:

```text
HTTP 403
```

This is particularly important for workspace isolation.

---

## 18.7 Resource Not Found

When a requested resource does not exist or is not available to the requesting user:

```text
HTTP 404
```

The implementation should avoid revealing whether unauthorized resources exist.

---

## 18.8 Internal Errors

Unexpected application failures return:

```text
HTTP 500
```

The client receives a safe error message.

Detailed stack traces and internal implementation information are recorded in backend logs rather than returned to users.

---

## 18.9 External API Failures

External academic or AI service failures should be handled separately from internal application failures.

Possible handling:

```text
External API Failure
       │
       ▼
Retry if appropriate
       │
       ├── Success → Continue
       │
       └── Failure
              │
              ▼
        Partial Result /
        Replanning / Error
```

The existing baseline explicitly requires retry and partial-result handling where possible. 

---

## 18.10 AI/Agent Failures

An AI agent failure should not automatically terminate the entire application.

The error is passed to the agentic runtime, which can determine whether to:

* Retry.
* Select an alternative route.
* Replan.
* Return partial results.
* Mark the workflow as failed.

The detailed agent failure strategy is defined in the later **Agentic AI** and **Adaptive Agentic Workflow** sections.

---

## 18.11 Database Errors

Database errors should be caught at the repository/service boundary and translated into application-level exceptions.

The database layer should not expose raw SQL/database errors to the frontend.

---

## 18.12 Logging

The backend logs:

* Incoming requests.
* Authentication events.
* AI workflow execution.
* Database operations.
* External API calls.
* Errors and exceptions.
* Performance metrics.

The existing baseline specifies structured logging for debugging and monitoring. 

Sensitive information must not be unnecessarily written to logs.

---

## 18.13 Error Response Structure

A consistent error structure should be used:

```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested resource was not found",
    "details": null
  }
}
```

The exact schema can be finalized with the API specification in Part 10.

---

# Part 3 — Backend Technical Summary

The backend implementation is therefore:

```text
                    Tauri + React
                          │
                          ▼
                     FastAPI
                          │
                    API Layer
                          │
                          ▼
                   Service Layer
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
          AI Layer               Platform Layer
              │                       │
              └───────────┬───────────┘
                          ▼
                  Repository Layer
                          │
                          ▼
                     PostgreSQL
```

The core implementation rules are:

1. **FastAPI is the backend/application entry point.**
2. **API routes contain no business logic.**
3. **Services contain application business logic.**
4. **Repositories abstract database access.**
5. **Repositories do not contain business logic.**
6. **FastAPI dependency injection supplies shared services and infrastructure.**
7. **Configuration is centralized and environment-driven.**
8. **Exceptions are centrally handled and consistently mapped to HTTP responses.**
9. **AI orchestration remains in the AI Layer rather than being embedded in FastAPI routes.**
10. **External failures are isolated and may result in retry, partial results, or agentic replanning.**

This keeps Part 3 consistent with the existing TDD backend specification and the fixed five-layer SAD architecture.  

**Part 3 — Backend Technical Design is complete.**

--- 

# Part 4 — Agentic AI Technical Design

This part defines the implementation-level design of the **AI Layer**. It translates the agent responsibilities defined in the AAS and the orchestration architecture defined in SAD v2.0 into concrete runtime components.

The central implementation principle is:

> **The Orchestration Agent decides what should happen next; specialized agents decide how to perform their assigned task.** 

The AI Layer therefore does **not** implement a permanently fixed research pipeline. It supports goal-driven planning, dynamic agent selection, execution, observation, evaluation, and replanning. 

---

# 19. AI Layer

## 19.1 Purpose

The AI Layer provides the agentic intelligence of the platform.

It is responsible for transforming a user's research goal into an adaptive sequence of research activities while coordinating the specialized agents required to accomplish that goal.

The AI Layer consists of:

```text
backend/app/ai/

├── orchestrator/
│   ├── supervisor.py
│   ├── planner.py
│   ├── router.py
│   ├── evaluator.py
│   ├── replanner.py
│   ├── agent_selector.py
│   ├── validator.py
│   └── registry.py
│
├── agents/
│   ├── base_agent.py
│   ├── literature_search.py
│   ├── paper_analysis.py
│   ├── literature_review.py
│   ├── research_gap.py
│   ├── outline.py
│   ├── writing.py
│   ├── citation.py
│   ├── conference.py
│   ├── journal.py
│   └── reviewer.py
│
├── workflows/
│   ├── graph.py
│   ├── state.py
│   ├── checkpoints.py
│   └── execution.py
│
├── prompts/
├── tools/
└── utils/
```

This structure is established in the existing TDD/AAS implementation mapping. 

---

## 19.2 AI Layer Components

The AI Layer is divided into five logical areas:

```text
AI Layer
│
├── Orchestration
│   ├── Supervisor
│   ├── Planner
│   ├── Agent Selector
│   ├── Evaluator
│   ├── Replanner
│   └── Agent Registry
│
├── Agent Execution
│   └── Agent Execution Engine
│
├── Specialized Agents
│   ├── Literature Search
│   ├── Paper Analysis
│   ├── Literature Review
│   ├── Research Gap
│   ├── Outline
│   ├── Academic Writing
│   ├── Citation
│   ├── Conference Recommendation
│   ├── Journal Recommendation
│   └── Reviewer Simulation
│
├── Workflow Runtime
│   ├── State
│   ├── Tasks
│   ├── Checkpoints
│   └── Execution History
│
└── Supporting Systems
    ├── Prompts
    └── Tools
```

---

## 19.3 AI Layer Boundary

The AI Layer communicates with the Platform Layer through defined services.

Agents must not directly access:

* PostgreSQL.
* Vector storage.
* The user's filesystem.
* Arbitrary external APIs.

Instead:

```text
Agent
  │
  ├── Context Request
  │       ↓
  │   Context Manager
  │
  └── Tool Request
          ↓
      Tool System
```

This preserves the architectural boundary established in the TDD foundation.

---

## 19.4 Specialized Agents

Version 1 contains the following specialized agents:

| Agent                           | Primary Responsibility                              |
| ------------------------------- | --------------------------------------------------- |
| Literature Search Agent         | Retrieve relevant academic literature               |
| Paper Analysis Agent            | Extract and summarize paper information             |
| Literature Review Agent         | Compare and synthesize multiple papers              |
| Research Gap Agent              | Identify gaps, limitations and future opportunities |
| Outline Generation Agent        | Create structured research outlines                 |
| Academic Writing Agent          | Improve academic writing                            |
| Citation Agent                  | Generate and format citations                       |
| Conference Recommendation Agent | Recommend relevant conferences                      |
| Journal Recommendation Agent    | Recommend relevant journals                         |
| Reviewer Simulation Agent       | Simulate academic reviewer feedback                 |

These responsibilities correspond to the project methodology and AAS agent definitions. 

---

# 20. Orchestration Agent

## 20.1 Purpose

The Orchestration Agent is the **central controller of the AI Layer**.

In the implementation, the Orchestration Agent is represented by the **Supervisor**, working with the workflow runtime.

The established implementation mapping is:

```text
AAS Orchestration Agent
          │
          ▼
Supervisor + LangGraph
```



The Supervisor does not perform specialized research tasks itself.

---

## 20.2 Responsibilities

The Orchestration Agent is responsible for:

* Understanding the research goal.
* Establishing success criteria.
* Creating the initial plan.
* Decomposing the goal into tasks.
* Selecting appropriate agents.
* Dispatching tasks.
* Observing results.
* Evaluating progress.
* Detecting insufficient evidence.
* Creating additional tasks.
* Skipping unnecessary tasks.
* Replanning.
* Handling execution failures.
* Determining whether the goal has been sufficiently achieved.

The existing agentic specification defines these responsibilities explicitly. 

---

## 20.3 Orchestration Boundary

The Orchestration Agent does **not**:

* Parse PDFs directly.
* Search academic databases directly.
* Generate citations directly.
* Write research content directly.
* Access the filesystem directly.
* Access PostgreSQL directly.
* Call arbitrary external APIs directly.

Instead:

```text
Orchestration Agent
        │
        ├── Planner
        ├── Agent Registry
        ├── Agent Selector
        ├── Execution Engine
        ├── Evaluator
        └── Replanner
```

This keeps workflow control separate from task execution. 

---

## 20.4 Orchestration Lifecycle

```text
Research Goal
      │
      ▼
Goal Understanding
      │
      ▼
Success Criteria
      │
      ▼
Initial Plan
      │
      ▼
Task Selection
      │
      ▼
Agent Selection
      │
      ▼
Agent Execution
      │
      ▼
Observation
      │
      ▼
Evaluation
      │
 ┌────┼───────────────┐
 ▼    ▼               ▼
Next Replan          Finish
Task
```

The important property is that the next action is determined from the current workflow state and evaluation rather than from a permanently fixed sequence.

---

## 20.5 Orchestrator Interface

Conceptually:

```python
class OrchestrationAgent:

    async def start_workflow(
        self,
        goal: str,
        workspace_id: str
    ) -> WorkflowResult:
        ...

    async def execute_next_step(
        self,
        workflow_id: str
    ) -> ExecutionDecision:
        ...

    async def evaluate_progress(
        self,
        workflow_id: str
    ) -> EvaluationResult:
        ...

    async def replan(
        self,
        workflow_id: str
    ) -> ResearchPlan:
        ...
```

The interface represents orchestration responsibilities; detailed schemas are defined in the later workflow and agent-communication sections.

---

## 20.6 Supervisor and LangGraph

The Supervisor uses LangGraph as the workflow execution mechanism.

Conceptually:

```text
Supervisor
    │
    ▼
LangGraph State
    │
    ├── Planner
    ├── Router
    ├── Agent Node
    ├── Evaluator
    └── Replanner
```

LangGraph manages execution transitions and shared workflow state; the Supervisor remains responsible for workflow-level decisions.

---

# 21. Agent Registry

## 21.1 Purpose

The Agent Registry maintains information about available agents.

The registry allows the Orchestration Agent to discover which agent capabilities are currently available.

The registry stores information such as:

```text
Agent Name
Agent Type
Capabilities
Supported Inputs
Supported Outputs
Available Tools
Status
Version
```



---

## 21.2 Registry Structure

Conceptually:

```text
Agent Registry
│
├── LiteratureSearchAgent
├── PaperAnalysisAgent
├── LiteratureReviewAgent
├── ResearchGapAgent
├── OutlineAgent
├── WritingAgent
├── CitationAgent
├── ConferenceAgent
├── JournalAgent
└── ReviewerAgent
```

---

## 21.3 Agent Definition

Each registry entry contains the information required to determine whether the agent is suitable for a task.

```python
class AgentDefinition:

    agent_id: str
    name: str
    version: str
    capabilities: list[str]

    supported_inputs: list[str]
    supported_outputs: list[str]

    allowed_tools: list[str]

    status: str
```

The exact persistence model for agent execution metadata is defined later in the database section.

---

## 21.4 Agent Registration

An agent must be registered before it can be selected for execution.

Registration defines:

1. Agent identity.
2. Capabilities.
3. Supported inputs.
4. Supported outputs.
5. Permitted tools.
6. Context requirements.
7. Output schema.
8. Failure-handling behavior.
9. Version.

The AAS specifies this registration process as the mechanism for adding new agents without changing the fundamental architecture. 

---

## 21.5 Agent Versioning

Agents support explicit versions.

Example:

```text
LiteratureSearchAgent v1.0
LiteratureSearchAgent v1.1
```

The registry determines which version is available/active.

Versioning supports controlled changes to agent behavior without changing the overall orchestration architecture. 

---

## 21.6 Agent Availability

An agent may have a status such as:

```text
AVAILABLE
DISABLED
INITIALIZING
UNAVAILABLE
```

Only eligible agents should be considered by the Agent Selector.

---

# 22. Agent Execution Engine

## 22.1 Purpose

The Agent Execution Engine is responsible for running a selected specialized agent.

Its responsibility begins after the Orchestration Agent has selected the task and agent.

```text
Task
 │
 ▼
Agent Selection
 │
 ▼
Execution Engine
 │
 ▼
Agent
 │
 ▼
Result
```

The Execution Engine does not determine the overall research strategy.

---

## 22.2 Execution Responsibilities

The Execution Engine manages:

* Agent initialization.
* Input preparation.
* Context acquisition.
* Prompt preparation.
* Tool availability.
* LLM invocation through configured interfaces.
* Agent execution.
* Output collection.
* Result normalization.
* Execution metadata.
* Failure propagation.

---

## 22.3 Execution Interface

Conceptually:

```python
class AgentExecutionEngine:

    async def execute(
        self,
        agent: AgentDefinition,
        task: ResearchTask,
        state: WorkflowState
    ) -> AgentResult:
        ...
```

The detailed `Agent`, `AgentResult`, and communication schemas are specified in **Part 5 — Agent Execution & Communication**.

---

## 22.4 Execution Flow

```text
Selected Task
      │
      ▼
Selected Agent
      │
      ▼
Load Agent Definition
      │
      ▼
Prepare Inputs
      │
      ▼
Retrieve Required Context
      │
      ▼
Prepare Execution
      │
      ▼
Run Agent
      │
      ├──── Tool Request ────► Tool System
      │                              │
      │◄──────── Tool Result ────────┘
      │
      ▼
Agent Output
      │
      ▼
Validation
      │
      ▼
Agent Result
```

Output validation is required before the result becomes part of workflow state. 

---

## 22.5 Execution Isolation

A specialized agent executes within the permissions defined by its registry configuration.

For example:

```text
Literature Search Agent
    │
    ├── Academic Search Tool ✓
    ├── Retrieval Context ✓
    └── Database Direct Access ✗
```

The execution engine therefore enforces the agent's allowed capabilities rather than granting unrestricted access.

---

## 22.6 Agent Failure

If an agent fails, the Execution Engine returns a structured failure to the workflow runtime.

```text
Agent Execution
      │
      X
      ▼
Agent Failure
      │
      ▼
Execution Engine
      │
      ▼
Orchestrator / Evaluator
      │
      ├── Retry
      ├── Replan
      ├── Alternative Agent
      └── Fail Workflow
```

The exact recovery behavior is part of the adaptive workflow design.

---

# 23. Dynamic Planning

## 23.1 Purpose

Dynamic Planning allows the system to convert a research goal into an initial plan while retaining the ability to change that plan as new information becomes available.

The initial plan is therefore **not a permanent workflow definition**.

---

## 23.2 Planning Flow

```text
Research Goal
      │
      ▼
Goal Analysis
      │
      ▼
Success Criteria
      │
      ▼
Initial Plan
      │
      ▼
Executable Tasks
```

The Planner works under the control of the Orchestration Agent.

---

## 23.3 Plan Structure

A research plan contains:

```python
class ResearchPlan:

    plan_id: str
    version: int

    objective: str

    success_criteria: list[str]

    tasks: list[ResearchTask]
```

Each plan version represents the current execution hypothesis.

---

## 23.4 Task Structure

A task conceptually contains:

```python
class ResearchTask:

    task_id: str
    objective: str

    required_capabilities: list[str]

    dependencies: list[str]

    status: str

    priority: int
```

Task execution state is maintained separately from the agent definition.

---

## 23.5 Initial Planning Example

Research goal:

```text
Identify meaningful research gaps in
privacy-preserving federated learning
for healthcare.
```

The Planner may initially create:

```text
Task 1 → Search relevant literature
Task 2 → Analyze relevant papers
Task 3 → Compare methodologies
Task 4 → Identify research gaps
```

This is the **initial plan**, not a guaranteed execution sequence.

---

## 23.6 Evidence-Driven Replanning

Suppose the Literature Search Agent returns too few relevant papers.

The Evaluator may determine:

```text
Evidence coverage = insufficient
```

The Orchestrator can then request a new plan:

```text
Plan v2

Task 1 → Search broader literature
Task 2 → Analyze relevant papers
Task 3 → Compare methodologies
Task 4 → Identify research gaps
```

The system therefore adapts according to observations.

---

## 23.7 Dynamic Task Creation

The Planner/Replanner may create additional tasks when required.

Example:

```text
Observation:
Evidence insufficient.

New task:
Search literature specifically for
privacy-preserving healthcare datasets.
```

The Task Manager then registers the new task for execution.

---

## 23.8 Dynamic Task Removal

A task may become unnecessary.

Example:

```text
Original task:
Search benchmark datasets

Observation:
Required benchmark information is already
available in the workspace.

Decision:
Skip task.
```

The task is marked as skipped rather than executed unnecessarily.

---

## 23.9 Dynamic Task Modification

A task can be refined based on observations.

Before:

```text
Analyze papers
```

After replanning:

```text
Analyze privacy mechanisms and
evaluation methodologies in the selected papers
```

The revised task is then executed using the appropriate agent.

---

## 23.10 Plan Versioning

Every significant replan creates a new plan version.

```text
Plan v1
   │
   ▼
Observation
   │
   ▼
Evaluation
   │
   ▼
Replan
   │
   ▼
Plan v2
```

This supports:

* Debugging.
* Execution history.
* Recovery.
* Understanding why the workflow changed.

---

# 24. Dynamic Agent Selection

## 24.1 Purpose

Dynamic Agent Selection determines which registered agent is best suited to perform the current task.

Selection is based on **capabilities**, not hard-coded task-to-agent mappings.

The established design explicitly requires capability-based selection. 

---

## 24.2 Selection Flow

```text
Research Task
      │
      ▼
Required Capabilities
      │
      ▼
Agent Registry
      │
      ▼
Candidate Agents
      │
      ▼
Eligibility Filtering
      │
      ▼
Agent Selection
      │
      ▼
Execution Engine
```

---

## 24.3 Required Capabilities

A task specifies the capabilities required to complete it.

Example:

```text
Task:
Find additional academic papers about
privacy-preserving healthcare federated learning.

Required capabilities:
- literature_search
- academic_retrieval
```

The registry is queried for agents providing these capabilities.

---

## 24.4 Capability Matching

Conceptually:

```python
def find_candidates(
    task: ResearchTask,
    registry: AgentRegistry
):
    return [
        agent
        for agent in registry.available_agents()
        if all(
            capability in agent.capabilities
            for capability in task.required_capabilities
        )
    ]
```

This is conceptual implementation logic; the final selection mechanism may additionally consider agent status, supported inputs, tools, and version.

---

## 24.5 Eligibility Filtering

Before selecting an agent, the system checks:

* Agent availability.
* Required capabilities.
* Input compatibility.
* Output compatibility.
* Allowed tools.
* Required context.
* Version/status constraints.

```text
Candidate Agent
      │
      ├── Available?
      ├── Capabilities match?
      ├── Inputs supported?
      ├── Tools permitted?
      └── Context available?
              │
              ▼
          Eligible Agent
```

---

## 24.6 Selection Must Not Be Hard-Coded

The implementation must avoid logic such as:

```python
if task == "search":
    agent = LiteratureSearchAgent()
```

Instead:

```text
Task
 │
 ▼
Required Capabilities
 │
 ▼
Agent Registry
 │
 ▼
Matching Agents
 │
 ▼
Selection
```

This allows additional agents to be introduced without changing the fundamental architecture. 

---

## 24.7 Alternative Agent Selection

If the preferred agent becomes unavailable, the selector may choose another compatible registered agent.

```text
Primary Agent
     │
     X unavailable
     │
     ▼
Agent Registry
     │
     ▼
Compatible Alternative
```

The alternative must still satisfy the task's required capabilities and constraints.

---

## 24.8 Selection Interface

Conceptually:

```python
class AgentSelector:

    async def select(
        self,
        task: ResearchTask,
        state: WorkflowState
    ) -> AgentDefinition:
        ...
```

The workflow state is supplied because agent selection can depend on the current execution context, not merely the task name.

---

## 24.9 Agentic Selection Example

Consider:

```text
Goal:
Identify research gaps.
```

The current workflow state shows:

```text
Literature coverage = insufficient
```

The Orchestrator creates:

```text
Task:
Perform additional literature retrieval.
```

The Agent Selector identifies:

```text
Capabilities:
literature_search
academic_retrieval
```

and selects:

```text
LiteratureSearchAgent
```

After execution:

```text
Evidence coverage = sufficient
```

The next task may require:

```text
Capabilities:
paper_comparison
methodology_analysis
```

The Selector can therefore choose a different specialized agent.

The next agent is determined from the **current task and state**, not from a hard-coded sequence.

---

# Part 4 — Agentic AI Technical Summary

The complete implementation relationship is:

```text
                       Research Goal
                            │
                            ▼
                    Orchestration Agent
                  (Supervisor + LangGraph)
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
           Planner       Registry      Evaluator
              │             │             │
              └──────┬──────┘             │
                     ▼                    │
              Dynamic Selection           │
                     │                    │
                     ▼                    │
              Execution Engine            │
                     │                    │
          ┌──────────┼──────────┐         │
          ▼          ▼          ▼         │
       Search     Analysis    Writing     │
       Agent       Agent       Agent      │
          │          │          │         │
          └──────────┼──────────┘         │
                     ▼                    │
                  Results                 │
                     │                    │
                     ▼                    │
                 Evaluation ◄─────────────┘
                     │
             ┌───────┴────────┐
             ▼                ▼
          Complete          Replan
                              │
                              ▼
                           New Plan
                              │
                              ▼
                         New Selection
```

### Part 4 establishes these implementation rules

1. **The Supervisor is the implementation of the Orchestration Agent.**
2. **LangGraph provides the workflow execution mechanism.**
3. **Specialized agents perform domain-specific research tasks.**
4. **The Agent Registry provides capability-based agent discovery.**
5. **The Agent Execution Engine executes selected agents.**
6. **The Planner creates an initial execution plan.**
7. **The Replanner can modify that plan based on observations and evaluation.**
8. **Agent selection is capability-based rather than hard-coded.**
9. **Agent failures are returned to the orchestration/runtime layer for recovery decisions.**
10. **Workflow state and checkpoints support adaptive and recoverable execution.**
11. **Agents do not directly access databases or the filesystem.**
12. **The architecture remains the fixed five-layer architecture; agentic behavior is implemented inside the AI Layer.**

These principles are directly consistent with the existing TDD implementation structure and the AAS requirement that the system support dynamic agent selection, evaluation, replanning, iterative execution, conditional execution, parallel execution, and controlled autonomy. 

**Part 4 — Agentic AI Technical Design is complete.**

---

# Part 5 — Agent Execution & Communication

This part defines the implementation-level mechanisms used after the Orchestration Agent has selected a task and an agent. It establishes the common agent interface, execution state, context injection, controlled tool access, output validation, and structured communication between the orchestration runtime and specialized agents.

The design follows the established principle that **the Orchestration Agent controls workflow decisions, while specialized agents execute assigned tasks**. The existing TDD baseline also specifies `base_agent.py`, structured agent execution, context retrieval, tool access, and output validation as core AI-layer components. 

---

# 25. Agent Interface

## 25.1 Purpose

All specialized agents shall implement a common interface.

The purpose of the common interface is to ensure that the Agent Execution Engine can execute different agents without requiring agent-specific execution logic.

```text
id="agent-interface"
AgentExecutionEngine
        │
        ▼
   BaseAgent
        │
   ┌────┼────────────┬─────────────┐
   ▼    ▼            ▼             ▼
Search Analysis   Writing       Citation
Agent   Agent       Agent          Agent
```

This allows the orchestration system to treat specialized agents uniformly.

---

## 25.2 Base Agent

The common implementation is represented by:

```text
backend/app/ai/agents/base_agent.py
```

Conceptually:

```python
class BaseAgent:

    agent_id: str
    name: str
    version: str
    capabilities: list[str]

    async def execute(
        self,
        task,
        state,
        context
    ):
        ...
```

The exact request and response schemas are defined later in this section.

---

## 25.3 Agent Responsibilities

A specialized agent is responsible for:

* Understanding its assigned task.
* Using the supplied context.
* Using only permitted tools.
* Performing its specialized operation.
* Producing a structured result.
* Reporting execution status.
* Returning evidence where applicable.
* Reporting errors or limitations.

The specialized agent is **not responsible for selecting the next agent**.

---

## 25.4 Specialized Agent Examples

The common interface is implemented by agents such as:

```text
LiteratureSearchAgent
PaperAnalysisAgent
LiteratureReviewAgent
ResearchGapAgent
OutlineAgent
WritingAgent
CitationAgent
ConferenceAgent
JournalAgent
ReviewerAgent
```

These correspond to the specialized agents established in the project AI architecture. 

---

## 25.5 Agent Metadata

Each agent exposes metadata required by the Agent Registry:

```text
Agent ID
Agent Name
Version
Capabilities
Supported Inputs
Supported Outputs
Required Context
Allowed Tools
Status
```

This information allows the Dynamic Agent Selector to determine whether an agent is suitable for a task.

---

## 25.6 Agent Lifecycle

The standard execution lifecycle is:

```text
Registered
    │
    ▼
Selected
    │
    ▼
Initialized
    │
    ▼
Context Prepared
    │
    ▼
Executing
    │
    ▼
Output Generated
    │
    ▼
Validated
    │
    ▼
Completed
```

Failure at any stage produces a structured execution result that is returned to the orchestration runtime.

---

# 26. Agent State

## 26.1 Purpose

Agent state represents the information required during an individual agent execution.

Agent state should be separated from global workflow state.

```text
Workflow State
      │
      ├── Agent Task
      ├── Context
      ├── Previous Results
      └── Execution Metadata
                │
                ▼
           Agent State
```

The workflow remains the authoritative source for overall research progress.

---

## 26.2 Agent State Contents

An agent execution may contain:

```text
Agent ID
Execution ID
Task ID
Workflow ID
Input
Context
Tool Results
Intermediate Information
Output
Status
Error
Metadata
```

---

## 26.3 Conceptual Agent State Model

```python
class AgentState:

    workflow_id: str
    task_id: str
    execution_id: str

    agent_id: str

    input: dict
    context: dict

    tool_results: list

    output: dict | None

    status: str
    error: str | None
```

The exact persistent database representation is defined later in **Part 9 — Database & Data Models**.

---

## 26.4 Agent Execution Status

An execution may transition through:

```text
PENDING
   │
   ▼
INITIALIZING
   │
   ▼
RUNNING
   │
   ├───────────────┐
   ▼               ▼
COMPLETED        FAILED
                   │
                   ▼
                 RETRY /
                 REPLAN
```

Additional status values may be introduced where required by the final workflow state model.

---

## 26.5 Relationship to Workflow State

The relationship is:

```text
Workflow State
│
├── Current Goal
├── Current Plan
├── Tasks
├── Completed Tasks
├── Pending Tasks
├── Agent Executions
└── Evaluation
        │
        ▼
Agent State
│
├── Current Task
├── Input
├── Context
├── Tool Results
└── Output
```

The agent does not independently modify global workflow decisions.

---

## 26.6 State Persistence

Important workflow and execution state should be checkpointed so that execution can recover from interruption.

The existing TDD specifies workflow state and checkpointing under:

```text
backend/app/ai/workflows/

├── state.py
├── checkpoints.py
└── execution.py
```



---

# 27. Context Injection

## 27.1 Purpose

Agents require research context to perform their tasks.

The system shall provide that context through the **Project Context Manager** rather than allowing agents to directly access workspace files or storage.

```text
Agent
  │
  ▼
Context Request
  │
  ▼
Project Context Manager
  │
  ├── Workspace
  ├── Knowledge
  ├── Memory
  └── Retrieval
  │
  ▼
Relevant Context
  │
  ▼
Agent
```

This maintains the platform-layer boundary established in the architecture.

---

## 27.2 Context Sources

Depending on the task, context may originate from:

* Workspace files.
* Indexed documents.
* Semantic retrieval.
* Project memory.
* Conversation memory.
* Previous workflow results.
* User-provided information.
* Academic search results.

The agent should receive only context relevant to its assigned task.

---

## 27.3 Context Request

Conceptually:

```python
class ContextRequest:

    workspace_id: str
    task_id: str

    query: str

    required_sources: list[str]

    max_results: int
```

The Context Manager resolves the request.

---

## 27.4 Context Injection Flow

```text
Task
 │
 ▼
Required Context
 │
 ▼
Context Manager
 │
 ├── Retrieve Documents
 ├── Retrieve Memory
 ├── Retrieve Conversation
 └── Retrieve Workflow Results
 │
 ▼
Context Builder
 │
 ▼
Context Package
 │
 ▼
Agent
```

---

## 27.5 Context Package

The agent receives a structured context package.

Conceptually:

```python
class ContextPackage:

    documents: list
    memories: list
    conversation: list
    workflow_results: list
    sources: list
```

The package may additionally contain metadata required for traceability.

---

## 27.6 Context Relevance

Context selection should be task-specific.

For example:

```text
Citation Agent
    ↓
Paper metadata
Citation sources
Relevant document passages
```

while:

```text
Research Gap Agent
    ↓
Multiple paper summaries
Methodology comparisons
Limitations
Future work
Research trends
```

The two agents therefore should not automatically receive the same complete workspace context.

---

## 27.7 Context Injection Boundary

Agents should not perform:

```text
Agent → filesystem
Agent → PostgreSQL
Agent → vector database
```

Instead:

```text
Agent
  ↓
Context Manager
  ↓
Platform Services
  ↓
Storage / Retrieval
```

This protects the separation between the AI Layer and Platform Layer.

---

## 27.8 Context and User Permission

Context retrieval must respect workspace authorization.

```text
User
 │
 ▼
Authorized Workspace
 │
 ▼
Context Manager
 │
 ▼
Permitted Context
 │
 ▼
Agent
```

An agent cannot use context from another user's workspace merely because the information exists in the system.

---

# 28. Tool Access

## 28.1 Purpose

Agents may require tools to perform specialized operations.

Examples include:

* Academic literature search.
* Document retrieval.
* Semantic search.
* Citation lookup.
* Metadata lookup.
* File/document processing.

Tools provide controlled capabilities to agents.

---

## 28.2 Tool Boundary

Agents do not receive unrestricted access to system resources.

Instead:

```text
Agent
  │
  ▼
Tool Request
  │
  ▼
Tool Access Layer
  │
  ▼
Authorized Tool
  │
  ▼
Tool Result
  │
  ▼
Agent
```

---

## 28.3 Tool Registry

Tools should be registered and associated with appropriate agents.

Conceptually:

```text
Tool Registry
│
├── AcademicSearchTool
├── DocumentRetrievalTool
├── SemanticSearchTool
├── CitationLookupTool
└── MetadataLookupTool
```

The exact tool list can expand as implementation progresses.

---

## 28.4 Agent Tool Permissions

An agent's registered definition specifies permitted tools.

Example:

```text
LiteratureSearchAgent
 ├── AcademicSearchTool ✓
 ├── MetadataLookupTool ✓
 └── DirectDatabaseTool ✗
```

This prevents agents from bypassing platform boundaries.

---

## 28.5 Tool Request

Conceptually:

```python
class ToolRequest:

    tool_name: str
    arguments: dict

    agent_id: str
    execution_id: str
```

The Tool Access Layer validates whether the agent is allowed to invoke the requested tool.

---

## 28.6 Tool Execution Flow

```text
Agent
 │
 ▼
Tool Request
 │
 ▼
Permission Check
 │
 ├── Denied → Tool Error
 │
 └── Allowed
       │
       ▼
   Tool Execution
       │
       ▼
   Tool Result
       │
       ▼
      Agent
```

---

## 28.7 External Academic Tools

Academic retrieval tools may communicate with external research services such as:

* Semantic Scholar.
* arXiv.
* CrossRef.
* OpenAlex.

The external service integration is kept behind the tool/service boundary rather than embedded inside specialized agent implementations.

---

## 28.8 Tool Failure

A tool failure should return a structured result.

```text
Tool Failure
    │
    ▼
Agent
    │
    ▼
Execution Result
    │
    ▼
Evaluator / Orchestrator
    │
    ├── Retry
    ├── Alternative Tool
    ├── Replan
    └── Continue with limitation
```

This supports the adaptive execution model.

---

# 29. Output Validation

## 29.1 Purpose

Every agent result must be validated before it becomes part of the workflow state.

The existing TDD specifically identifies output validation as a required orchestration component. 

The flow is:

```text
Agent Output
     │
     ▼
Output Validator
     │
     ├── Valid → Workflow State
     │
     └── Invalid → Correction / Retry / Failure
```

---

## 29.2 Validation Responsibilities

The validator checks:

* Required fields.
* Output structure.
* Data types.
* Completeness.
* Expected output format.
* Source/evidence structure where required.
* Status information.
* Error information.

---

## 29.3 Agent Result

Conceptually:

```python
class AgentResult:

    execution_id: str
    agent_id: str

    status: str

    result: dict

    sources: list
    evidence: list

    confidence: float | None

    warnings: list
    error: str | None
```

The final schema may vary by agent type while retaining a common outer result structure.

---

## 29.4 Validation Levels

Validation occurs at multiple levels.

### Structural Validation

Checks whether the response has the required structure.

```text
Required field missing
        ↓
Invalid
```

### Semantic/Task Validation

Checks whether the output actually addresses the assigned task.

```text
Task:
Find research gaps

Output:
Generic summary

        ↓

Task mismatch
        ↓
Invalid / Requires correction
```

### Evidence Validation

For evidence-based research outputs, the system verifies that sources/evidence are represented where required.

---

## 29.5 Validation Failure

If an output is invalid:

```text
Invalid Output
      │
      ▼
Validator
      │
      ▼
Orchestrator
      │
      ├── Retry Agent
      ├── Request Corrected Output
      ├── Replan
      └── Mark Task Failed
```

The validator itself does not decide the overall workflow strategy.

That remains the responsibility of the Orchestration Agent.

---

## 29.6 Partial Results

Where an agent produces useful partial information but cannot fully complete its task, the result may be returned as a partial result.

Example:

```text
Status: PARTIAL

Result:
12 relevant papers found.

Limitation:
Required publication metadata unavailable
for 2 papers.
```

The Orchestrator can then determine whether additional work is required.

---

# 30. Agent Communication Protocol

## 30.1 Purpose

Agent communication defines how the orchestration runtime communicates with specialized agents.

Communication should be structured and explicit rather than relying on unstructured text between internal components.

---

## 30.2 Communication Model

```text
Orchestrator
     │
     ▼
AgentExecutionEngine
     │
     ▼
AgentRequest
     │
     ▼
Specialized Agent
     │
     ▼
AgentResponse
     │
     ▼
Output Validator
     │
     ▼
Workflow State
```

---

## 30.3 Agent Request

A request should contain the minimum information required for execution.

Conceptually:

```python
class AgentRequest:

    workflow_id: str
    task_id: str
    execution_id: str

    agent_id: str

    objective: str

    input: dict

    context: ContextPackage

    allowed_tools: list[str]
```

This creates an explicit execution contract.

---

## 30.4 Agent Response

A response should provide:

```python
class AgentResponse:

    execution_id: str
    agent_id: str

    status: str

    result: dict

    evidence: list
    sources: list

    confidence: float | None

    warnings: list
    error: str | None
```

The response is then passed to the validator.

---

## 30.5 Communication Sequence

```text
Supervisor
    │
    │ AgentRequest
    ▼
Execution Engine
    │
    │ AgentRequest
    ▼
Specialized Agent
    │
    │ Tool Request (optional)
    ▼
Tool System
    │
    │ Tool Result
    ▼
Specialized Agent
    │
    │ AgentResponse
    ▼
Execution Engine
    │
    ▼
Validator
    │
    ▼
Workflow State
```

---

## 30.6 Agent-to-Agent Communication

Specialized agents should **not normally communicate directly with one another**.

Avoid:

```text
Literature Agent
       │
       ▼
Paper Analysis Agent
       │
       ▼
Research Gap Agent
```

as independent peer-to-peer control.

Instead:

```text
               Supervisor
              /    |     \
             ▼     ▼      ▼
        Literature Analysis Gap
           Agent      Agent   Agent
```

The Orchestration Agent remains the central workflow coordinator.

This prevents decentralized workflow decisions and preserves the established architecture.

---

## 30.7 Passing Results Between Agents

When the output of one agent is required by another, the result is placed into workflow state.

```text
Literature Search Agent
          │
          ▼
Validated Result
          │
          ▼
Workflow State
          │
          ▼
Supervisor
          │
          ▼
Paper Analysis Agent
          │
          ▼
Context Injection
          │
          ▼
Validated Result
```

The second agent therefore receives the required result through the workflow/context mechanism rather than through a direct agent-to-agent channel.

---

## 30.8 Communication Error

If communication fails:

```text
Agent Request
     │
     X
     ▼
Communication Failure
     │
     ▼
Execution Engine
     │
     ▼
Orchestrator
     │
     ├── Retry
     ├── Re-execute
     ├── Replan
     └── Fail
```

The failure must be represented in structured execution state.

---

## 30.9 Traceability

Every request and response should be associated with:

```text
Workflow ID
Task ID
Execution ID
Agent ID
Agent Version
```

This allows the system to reconstruct:

```text
Goal
 ↓
Plan
 ↓
Task
 ↓
Agent
 ↓
Execution
 ↓
Result
 ↓
Evaluation
```

and supports debugging, auditability, and workflow recovery.

---

# Part 5 — Technical Summary

The complete agent execution model is:

```text
                    Research Goal
                         │
                         ▼
                  Orchestration Agent
                         │
                         ▼
                   Research Task
                         │
                         ▼
                   Agent Selector
                         │
                         ▼
                  Agent Registry
                         │
                         ▼
                 Selected Agent
                         │
                         ▼
                Execution Engine
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
       Context         Tools         Agent State
       Manager       (controlled)       │
          │              │              │
          └──────────────┼──────────────┘
                         ▼
                  Specialized Agent
                         │
                         ▼
                   Agent Response
                         │
                         ▼
                  Output Validator
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
            Valid                 Invalid
              │                     │
              ▼                     ▼
       Workflow State          Retry / Replan
              │
              ▼
            Evaluator
              │
              ▼
        Next Decision
```

### Part 5 establishes these implementation rules

1. **Every specialized agent implements a common `BaseAgent` interface.**
2. **Agent state is separated from global workflow state.**
3. **The Project Context Manager is the controlled source of research context.**
4. **Agents cannot directly access the filesystem or database.**
5. **Tool access is explicitly controlled by agent permissions.**
6. **Agent outputs use structured response objects.**
7. **Every output passes through validation before entering workflow state.**
8. **Invalid outputs can trigger correction, retry, or replanning.**
9. **Agent-to-agent workflow control remains centralized through the Supervisor.**
10. **Results required by another agent are passed through workflow state/context rather than uncontrolled peer-to-peer communication.**
11. **Workflow, task, execution, agent, and version identifiers provide end-to-end traceability.**
12. **Agent failures are returned to the orchestration layer so the adaptive workflow can determine the appropriate next action.**

This keeps Part 5 consistent with the fixed architecture established in Parts 1–4 and preserves the goal-driven, centrally orchestrated agentic model rather than turning the system into a collection of directly communicating agents.

--- 

# Part 6 — Adaptive Agentic Workflow

This part defines how the Agentic AI Research Assistant executes research goals dynamically rather than following a permanently fixed sequence of agents.

The workflow is implemented around the established **Supervisor + LangGraph** design. The workflow maintains shared state, executes selected agents, observes results, evaluates progress, and can replan when the current approach is insufficient. The existing TDD baseline identifies workflow state, graph execution, checkpoints, conditional routing, parallel execution, and controlled execution as core implementation concerns. 

The fundamental execution model is:

```text id="adaptive-loop"
Research Goal
     │
     ▼
Initial Planning
     │
     ▼
Agent Selection
     │
     ▼
Agent Execution
     │
     ▼
Observation
     │
     ▼
Evaluation
     │
     ├─────────────── Goal achieved ──────────────► Complete
     │
     ▼
Replanning
     │
     ▼
New Task / Agent Selection
     │
     └──────────────────────► Execution
```

This is the core mechanism that makes the workflow **agentic even when many individual tasks are naturally sequential**: the sequence is determined and can be modified based on the current goal, state, observations, and evaluation.

---

# 31. Execution Loop

## 31.1 Purpose

The Execution Loop controls the lifecycle of an agentic research workflow.

It repeatedly performs:

1. Select the current task.
2. Select an appropriate agent.
3. Execute the agent.
4. Observe the result.
5. Evaluate progress.
6. Decide whether to complete, continue, or replan.

---

## 31.2 Execution Loop Architecture

```text id="exec-loop"
                 Workflow State
                       │
                       ▼
                 Select Task
                       │
                       ▼
                 Select Agent
                       │
                       ▼
                 Execute Agent
                       │
                       ▼
                   Observe
                       │
                       ▼
                  Evaluate
                       │
             ┌─────────┼──────────┐
             ▼         ▼          ▼
          Complete   Continue    Replan
             │         │          │
             ▼         │          ▼
           Finish      │       New Plan
                       │          │
                       └────┬─────┘
                            ▼
                       Next Task
```

The workflow graph provides the runtime mechanism for these transitions.

---

## 31.3 Workflow State

The Execution Loop operates against shared workflow state.

Conceptually:

```python id="workflow-state"
class WorkflowState:

    workflow_id: str

    goal: str
    success_criteria: list[str]

    current_plan: object

    pending_tasks: list
    completed_tasks: list

    current_task: object | None

    agent_results: list
    observations: list
    evaluations: list

    iteration: int

    status: str
```

The detailed database representation is defined later in **Part 9 — Database & Data Models**.

---

## 31.4 Loop Execution

The execution loop should conceptually follow:

```python id="loop-code"
while not goal_completed:

    task = select_next_task(state)

    agent = select_agent(task, state)

    result = execute_agent(agent, task, state)

    observation = observe(result, state)

    evaluation = evaluate(observation, state)

    if evaluation.goal_completed:
        complete_workflow()

    elif evaluation.requires_replanning:
        replan()

    else:
        continue()
```

This is conceptual implementation logic. The actual runtime is implemented through the workflow graph rather than an unrestricted procedural loop.

---

## 31.5 Execution Limits

The loop must be bounded.

The workflow should support limits such as:

* Maximum iterations.
* Maximum execution time.
* Maximum agent executions.
* Maximum external API calls.
* Maximum retries.

This prevents uncontrolled execution.

---

## 31.6 Checkpointing

Workflow state should be checkpointed during execution.

```text id="checkpoint-flow"
Workflow State
      │
      ▼
Checkpoint
      │
      ▼
Continue Execution
```

If execution is interrupted:

```text id="recovery-flow"
Checkpoint
    │
    ▼
Restore State
    │
    ▼
Resume Workflow
```

The existing TDD establishes checkpointing as part of the workflow implementation. 

---

# 32. Observation

## 32.1 Purpose

Observation converts an agent's execution result into information about the current state of the research workflow.

The Orchestration Agent should not treat every agent output simply as a final answer.

Instead, it should determine what the result means for the **current research objective**.

---

## 32.2 Observation Flow

```text id="observation-flow"
Agent
  │
  ▼
Agent Result
  │
  ▼
Observation
  │
  ├── Evidence
  ├── Findings
  ├── Limitations
  ├── Confidence
  ├── Errors
  └── Missing Information
  │
  ▼
Workflow State
```

---

## 32.3 Observation Contents

An observation may contain:

```text id="obs-fields"
Execution ID
Agent ID
Task ID
Result Status
Findings
Evidence
Sources
Confidence
Warnings
Errors
Missing Information
```

---

## 32.4 Evidence Observation

For research tasks, observations should preserve source information.

Example:

```text id="evidence-example"
Observation:

12 relevant papers retrieved.

Evidence:
- 8 papers directly address the research topic.
- 4 papers address related problems.

Coverage:
Moderate

Missing:
Limited evidence from recent healthcare datasets.
```

The observation therefore provides information that can influence subsequent planning.

---

## 32.5 Negative Observations

An observation can also represent failure or insufficient evidence.

Example:

```text id="negative-observation"
Observation:

Only 3 relevant papers found.

Assessment:
Insufficient literature coverage.

Required action:
Broaden search strategy.
```

This is an important part of adaptive behavior.

---

## 32.6 Observation and State Update

The observed result is added to workflow state.

```text id="state-update"
Agent Result
     │
     ▼
Observation
     │
     ▼
Workflow State
     │
     ├── Findings
     ├── Evidence
     ├── Completed Task
     └── New Constraints
```

The state then becomes the input for evaluation.

---

# 33. Evaluation

## 33.1 Purpose

Evaluation determines whether the current workflow state is sufficiently progressing toward the research goal.

The Evaluator operates at the **workflow level**, rather than simply checking whether an individual agent returned a technically valid response.

---

## 33.2 Validation vs Evaluation

These are different operations.

### Output Validation

Answers:

> Is this agent response structurally valid?

```text id="validation-vs-eval1"
Agent Output
     │
     ▼
Validator
     │
     ▼
Valid / Invalid
```

### Workflow Evaluation

Answers:

> Does the current result move the research workflow sufficiently toward the goal?

```text id="validation-vs-eval2"
Workflow State
     │
     ▼
Evaluator
     │
     ▼
Progress / Insufficient / Complete
```

Output validation is defined in Part 5; workflow evaluation is defined here.

---

## 33.3 Evaluation Criteria

Depending on the research goal, evaluation may consider:

* Evidence sufficiency.
* Literature coverage.
* Task completion.
* Source relevance.
* Research completeness.
* Output quality.
* Confidence.
* Remaining information gaps.
* Success criteria.

---

## 33.4 Evaluation Result

Conceptually:

```python id="eval-result"
class EvaluationResult:

    goal_completed: bool

    progress_score: float

    requires_replanning: bool

    completed_criteria: list[str]

    unmet_criteria: list[str]

    observations: list[str]

    recommendations: list[str]
```

---

## 33.5 Evaluation Example

Research goal:

```text id="eval-example"
Identify research gaps in
privacy-preserving federated learning.
```

After several executions:

```text id="eval-state"
Literature coverage: Good
Methodology comparison: Good
Limitations extracted: Good
Research gaps: Partial
```

Evaluation:

```text id="eval-decision"
Goal completed: NO

Unmet criterion:
Meaningful research gaps not sufficiently supported.

Decision:
REPLAN
```

The system therefore does not stop simply because all initially planned tasks were executed.

---

## 33.6 Evaluation Outcomes

The Evaluator can produce three primary outcomes:

```text id="evaluation-outcomes"
                 Evaluation
                     │
        ┌────────────┼─────────────┐
        ▼            ▼             ▼
     Complete     Continue       Replan
```

### Complete

The research objective is sufficiently satisfied.

### Continue

The current plan remains appropriate and additional planned work should continue.

### Replan

The current approach is insufficient or new information requires a different approach.

---

# 34. Replanning

## 34.1 Purpose

Replanning allows the system to modify its research strategy based on observations and evaluation.

This is one of the primary mechanisms that distinguishes the workflow from a fixed pipeline.

---

## 34.2 Replanning Flow

```text id="replan-flow"
Current Workflow State
         │
         ▼
      Evaluation
         │
         ▼
   Replanning Required
         │
         ▼
       Replanner
         │
         ▼
     New Plan
         │
         ▼
   New Task Selection
```

---

## 34.3 Replanning Triggers

Replanning may occur when:

* Evidence is insufficient.
* A task fails.
* A required agent becomes unavailable.
* Search results are too narrow.
* New findings introduce a previously unknown requirement.
* A planned task becomes unnecessary.
* A different research direction becomes more appropriate.
* Success criteria remain unmet.

---

## 34.4 Replanning Operations

The Replanner may:

* Add tasks.
* Remove tasks.
* Modify tasks.
* Change task priority.
* Change task dependencies.
* Select alternative capabilities.
* Expand the search scope.
* Narrow the search scope.
* Request additional evidence.

---

## 34.5 Example — Insufficient Literature

Initial plan:

```text id="replan-example"
1. Search literature
2. Analyze papers
3. Identify gaps
```

Observation:

```text id="replan-observation"
Only 5 relevant papers found.
Coverage insufficient.
```

Evaluation:

```text id="replan-evaluation"
Current evidence insufficient.
```

Replan:

```text id="replan-v2"
1. Broaden literature search
2. Search an additional academic source
3. Analyze newly retrieved papers
4. Compare methodologies
5. Identify gaps
```

The workflow then resumes execution from the updated plan.

---

## 34.6 Plan Versioning

Replanning should create a new plan version.

```text id="plan-versioning"
Plan v1
  │
  ▼
Observation
  │
  ▼
Evaluation
  │
  ▼
Replan
  │
  ▼
Plan v2
```

This supports workflow traceability and debugging.

---

## 34.7 Replanning Does Not Reset the Workflow

Replanning does not discard all previous work.

Previously validated results remain available in workflow state and project context.

```text id="preserve-results"
Plan v1 Results
       │
       ├── Literature
       ├── Analysis
       └── Evidence
              │
              ▼
          Plan v2
              │
              ▼
      Additional Work
```

This prevents unnecessary repeated execution.

---

# 35. Iteration

## 35.1 Purpose

Iteration represents repeated execution cycles used to progressively improve the research result.

An iteration is one complete cycle of:

```text id="iteration-cycle"
Execute
  ↓
Observe
  ↓
Evaluate
  ↓
Continue / Replan
```

---

## 35.2 Iteration Counter

The workflow state maintains an iteration counter.

```text id="iteration-counter"
iteration = 1
     ↓
Execute
     ↓
Evaluate
     ↓
iteration = 2
     ↓
Execute
```

This enables controlled execution.

---

## 35.3 Iteration Example

```text id="iteration-example"
Iteration 1
────────────────
Search literature
Analyze initial papers

Evaluation:
Evidence insufficient


Iteration 2
────────────────
Expand search
Analyze additional papers

Evaluation:
Evidence sufficient
Gap analysis incomplete


Iteration 3
────────────────
Identify and validate gaps

Evaluation:
Goal satisfied
```

---

## 35.4 Iteration Limits

The system must enforce a maximum iteration limit.

Example:

```text id="iteration-limit"
MAX_ITERATIONS = configurable
```

If the limit is reached without satisfying the goal:

```text id="iteration-limit-result"
Maximum iterations reached
        │
        ▼
Workflow stopped
        │
        ▼
Partial result + limitation
```

The system should not continue indefinitely.

---

## 35.5 Iteration and Checkpoints

Each meaningful iteration should be recoverable through workflow checkpoints.

```text id="iteration-checkpoints"
Iteration 1
    │
 Checkpoint
    │
Iteration 2
    │
 Checkpoint
    │
Iteration 3
    │
 Checkpoint
```

---

# 36. Conditional Execution

## 36.1 Purpose

Conditional execution allows the workflow graph to choose different paths depending on the current workflow state.

This is essential for adaptive execution.

---

## 36.2 Conditional Routing

Conceptually:

```text id="conditional-routing"
                    Evaluation
                        │
             ┌──────────┼───────────┐
             ▼          ▼           ▼
          Complete   Continue     Replan
             │          │           │
             ▼          ▼           ▼
           Finish    Next Task    New Plan
```

The existing TDD explicitly identifies conditional routing as part of the workflow implementation. 

---

## 36.3 Example — Search Coverage

```text id="conditional-search"
Literature Search
       │
       ▼
Evaluate Coverage
       │
 ┌─────┴──────┐
 ▼            ▼
Sufficient   Insufficient
 │              │
 ▼              ▼
Analyze       Replan Search
Papers        Strategy
```

---

## 36.4 Example — Agent Failure

```text id="conditional-failure"
Agent Execution
       │
       ▼
Result
       │
 ┌─────┴──────────┐
 ▼                ▼
Success          Failure
 │                │
 ▼                ▼
Evaluate        Retry / Replan
```

---

## 36.5 Conditional Execution Implementation

LangGraph workflow nodes can use the current state to determine the next transition.

Conceptually:

```python id="conditional-code"
if state.evaluation.goal_completed:
    return "complete"

if state.evaluation.requires_replanning:
    return "replan"

return "continue"
```

The exact graph implementation is defined in `ai/workflows/graph.py`.

---

# 37. Parallel Execution

## 37.1 Purpose

Some tasks do not depend on one another and can be executed concurrently.

Parallel execution improves efficiency without requiring every workflow to be parallel.

---

## 37.2 Parallel Execution Example

Suppose the Planner determines:

```text id="parallel-example"
Task A → Analyze methodology
Task B → Analyze datasets
Task C → Analyze evaluation metrics
```

If these tasks are independent:

```text id="parallel-flow"
                 Research Papers
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
      Methodology   Dataset    Evaluation
        Agent        Agent        Agent
          │           │           │
          └───────────┼───────────┘
                      ▼
                Combined Results
```

The existing TDD explicitly includes parallel execution in the workflow design. 

---

## 37.3 Dependency-Based Parallelism

Parallel execution should only occur when task dependencies permit it.

Example:

```text id="parallel-dependencies"
Task A ───────► Task D
Task B ───────► Task D
Task C ───────► Task D
```

A, B, and C can execute concurrently.

Task D must wait for the required results.

---

## 37.4 Parallel Execution Flow

```text id="parallel-runtime"
Planner
  │
  ▼
Dependency Analysis
  │
  ▼
Independent Tasks
  │
  ├─────────┬─────────┐
  ▼         ▼         ▼
Agent A   Agent B   Agent C
  │         │         │
  └─────────┼─────────┘
            ▼
       Result Merge
            │
            ▼
        Evaluation
```

---

## 37.5 Result Aggregation

Parallel agent outputs must be independently validated before being combined.

```text id="parallel-validation"
Agent A → Validate ─┐
Agent B → Validate ─┼→ Aggregated State
Agent C → Validate ─┘
                         │
                         ▼
                      Evaluate
```

---

## 37.6 Parallel Failure

One parallel task may fail while others succeed.

```text id="parallel-failure"
Agent A → Success
Agent B → Failure
Agent C → Success
             │
             ▼
          Evaluation
             │
       ┌─────┴─────┐
       ▼           ▼
   Continue      Replan
```

The Orchestration Agent determines whether the failed task should be retried, replaced, or removed.

---

## 37.7 Parallelism Is Not Mandatory

The system must not force parallel execution where dependencies exist.

The Planner/Orchestrator determines whether tasks can safely execute concurrently.

Therefore:

```text id="parallel-rule"
Independent tasks → May execute in parallel
Dependent tasks   → Execute according to dependency
```

---

# 38. Goal Completion

## 38.1 Purpose

Goal Completion determines when the research workflow has achieved a sufficient state to stop execution.

The workflow must not terminate merely because all tasks in the initial plan have been executed.

Instead, completion is based on the **research goal and success criteria**.

---

## 38.2 Goal Completion Flow

```text id="goal-completion"
Workflow State
     │
     ▼
Evaluator
     │
     ▼
Success Criteria
     │
 ┌───┴───────────────┐
 ▼                   ▼
Satisfied           Unsatisfied
 │                   │
 ▼                   ▼
Complete         Continue/Replan
```

---

## 38.3 Success Criteria

At the beginning of a workflow, the Orchestration Agent should establish success criteria.

Example:

```text id="success-criteria"
Goal:
Identify research gaps.

Success Criteria:
✓ Relevant literature sufficiently covered
✓ Major methodologies compared
✓ Important limitations identified
✓ Candidate research gaps supported by evidence
```

The workflow continues until these criteria are sufficiently satisfied or execution limits are reached.

---

## 38.4 Completion Evaluation

The Evaluator determines:

```text id="completion-eval"
Are the required success criteria satisfied?
          │
     ┌────┴────┐
     ▼         ▼
    YES        NO
     │         │
     ▼         ▼
 Complete   Continue/Replan
```

---

## 38.5 Completion Result

A completed workflow should produce a structured final result containing, where applicable:

```text id="completion-result"
Research Result
Sources
Evidence
Completed Tasks
Evaluation
Limitations
Workflow Metadata
```

This allows the user to understand not only the result but also the evidence supporting it.

---

## 38.6 Controlled Termination

A workflow may terminate because:

1. The goal is successfully completed.
2. The maximum iteration limit is reached.
3. The maximum execution time is reached.
4. The user cancels the workflow.
5. A non-recoverable failure occurs.

These outcomes should be distinguished.

```text id="termination"
                 Workflow Termination
                         │
       ┌─────────────────┼─────────────────┐
       ▼                 ▼                 ▼
   Successful          Limited           Failed
   Completion          Completion         Execution
       │                 │                 │
       ▼                 ▼                 ▼
    Complete        Partial Result      Error Result
```

---

## 38.7 User Control

The researcher remains able to stop the workflow.

```text id="user-cancel"
Running Workflow
      │
      ▼
User Cancel
      │
      ▼
Graceful Stop
      │
      ▼
Checkpoint State
      │
      ▼
Cancelled
```

This preserves the project's human-oversight requirement.

---

# Part 6 — Complete Adaptive Workflow

The complete runtime is:

```text id="complete-agentic"
                         USER GOAL
                            │
                            ▼
                    ORCHESTRATION AGENT
                    (Supervisor + LangGraph)
                            │
                            ▼
                         PLAN
                            │
                            ▼
                    SELECT NEXT TASK
                            │
                            ▼
                    SELECT AGENT
                            │
                            ▼
                    EXECUTE AGENT
                            │
                            ▼
                        OBSERVE
                            │
                            ▼
                       EVALUATE
                            │
              ┌─────────────┼──────────────┐
              ▼             ▼              ▼
          COMPLETE       CONTINUE        REPLAN
              │             │              │
              ▼             ▼              ▼
            FINISH      NEXT TASK       NEW PLAN
                            │              │
                            └──────┬───────┘
                                   ▼
                              ITERATE
                                   │
                    ┌──────────────┴─────────────┐
                    ▼                            ▼
             Independent Tasks              Dependent Tasks
                    │                            │
                    ▼                            ▼
             Parallel Execution            Conditional Order
                    │                            │
                    └──────────────┬─────────────┘
                                   ▼
                               EVALUATE
                                   │
                                   └────────► ...
```

## Core implementation rules established by Part 6

1. **The workflow is goal-driven, not a permanently fixed pipeline.**
2. **The Supervisor controls the execution loop.**
3. **LangGraph manages workflow state and transitions.**
4. **Observation converts agent results into workflow-relevant information.**
5. **Evaluation determines progress toward the research goal.**
6. **Replanning can add, remove, modify, or reprioritize tasks.**
7. **Previous validated results are preserved across replanning.**
8. **Iterations are bounded by configurable execution limits.**
9. **Conditional execution allows different workflow paths based on state.**
10. **Independent tasks may execute in parallel.**
11. **Dependent tasks execute according to their dependencies.**
12. **Goal completion is determined by success criteria, not merely by completion of the initial task list.**
13. **Agent failure can lead to retry, alternative execution, replanning, partial results, or workflow termination.**
14. **Checkpointing supports recovery of workflow state.**
15. **The user retains control and can cancel execution.**

This completes **Part 6 — Adaptive Agentic Workflow** while keeping the architecture fixed as **five layers with Supervisor + LangGraph inside the AI Layer**.

--- 

# Part 7 — Project Context & Workspace

This part defines the implementation-level design of the **Project Context Manager (PCM)** and the supporting workspace/knowledge-processing services.

The PCM is the core component of the **Platform Layer**. It maintains an up-to-date semantic representation of the active research workspace and provides contextual information to the AI Layer. The base design explicitly prevents AI agents from directly accessing project files; indexing, embedding generation, semantic retrieval, and project-memory management are handled through the PCM. 

The implementation covered here is:

```text id="part7-overview"
                    Active Workspace
                           │
                           ▼
                 Project Context Manager
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
      Workspace         Knowledge         Memory
      Services          Services         Services
          │                │                │
          ▼                ▼                ▼
      File Watcher      File Parser      Project Memory
          │                │
          ▼                ▼
      File Indexer       Chunking
                           │
                           ▼
                    Embedding Engine
                           │
                           ▼
                  Vector Database
                           │
                           ▼
                 Semantic Retrieval
                           │
                           ▼
                    Context Package
                           │
                           ▼
                       AI Layer
```

The workspace therefore acts as the central context source for the agents, while the PCM provides the controlled interface through which that context is accessed. 

---

# 39. Project Context Manager

## 39.1 Purpose

The **Project Context Manager (PCM)** maintains a unified semantic representation of the active research workspace and provides contextual knowledge to AI agents.

It is the central coordination component of the Platform Layer.

The PCM also provides the Orchestration Agent with contextual information required to evaluate the current research state during autonomous workflow execution. 

---

## 39.2 Core Responsibilities

The PCM is responsible for:

* Workspace management.
* File discovery.
* Folder indexing.
* File parsing.
* Metadata extraction.
* Embedding generation.
* Vector storage.
* Incremental index updates.
* File change detection.
* Semantic context retrieval.
* Project memory coordination.
* Retrieval of previous agent outputs.
* Retrieval of research evidence.
* Providing context required for autonomous workflow iterations.

These responsibilities are defined in the current project specification. 

---

## 39.3 PCM Architecture

```text id="pcm-architecture"
                     Project Context Manager
                               │
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
 Workspace Manager      Knowledge Services       Memory Manager
        │                      │                      │
        ▼                ┌─────┼─────┐              ▼
 File Watcher            ▼     ▼     ▼        Project Memory
        │             Parser Chunk Embed
        ▼                      │
 File Indexer                  ▼
                         Vector Storage
                               │
                               ▼
                     Context Retrieval Engine
```

---

## 39.4 PCM Inputs

The PCM accepts:

* Active workspace.
* Imported files.
* File updates.
* User requests.
* Current research goal.
* Current workflow state.



---

## 39.5 PCM Outputs

The PCM provides:

* Indexed workspace information.
* Semantic context.
* Relevant documents.
* Vector embeddings.
* Project memory.
* Relevant previous agent results.
* Research evidence.

These outputs are consumed by the AI Layer through controlled context interfaces. 

---

## 39.6 AI-to-PCM Boundary

The AI Layer does **not** directly access:

```text id="pcm-boundary-bad"
AI Agent
   ├── Filesystem ✗
   ├── PostgreSQL ✗
   └── Vector Database ✗
```

Instead:

```text id="pcm-boundary-good"
AI Agent
     │
     ▼
Context Request
     │
     ▼
Project Context Manager
     │
     ├── Workspace Services
     ├── Knowledge Services
     ├── Memory Services
     └── Storage Services
     │
     ▼
Context Package
     │
     ▼
AI Agent
```

This boundary is an explicit architectural rule. 

---

## 39.7 PCM Interface

Conceptually:

```python id="pcm-interface"
class ProjectContextManager:

    async def get_context(
        self,
        workspace_id: str,
        query: str,
        workflow_state=None
    ):
        ...

    async def index_workspace(
        self,
        workspace_id: str
    ):
        ...

    async def update_file(
        self,
        workspace_id: str,
        file_path: str
    ):
        ...

    async def remove_file(
        self,
        workspace_id: str,
        file_path: str
    ):
        ...
```

The exact API/service contracts are finalized in the later API and data-model sections.

---

## 39.8 Context During Agentic Execution

The PCM is not only used during initial document indexing.

During adaptive execution it can provide:

```text id="pcm-agentic"
Research Goal
     │
     ▼
Current Workflow State
     │
     ▼
Context Manager
     │
     ├── Relevant Documents
     ├── Previous Agent Results
     ├── Research Evidence
     └── Project Memory
     │
     ▼
Orchestration Agent
```

This allows later planning and evaluation decisions to use the latest available project information. 

---

# 40. Workspace Management

## 40.1 Purpose

Workspace Management provides the lifecycle management for research projects.

A Research Workspace is the primary working environment for a research project and may contain:

* Research papers.
* Notes.
* Source code.
* Datasets.
* Images.
* Generated reports.
* AI outputs.
* Research goals.
* Autonomous workflow state.

The workspace acts as the central context source for the AI agents. 

---

## 40.2 Workspace Manager

The Workspace Manager maintains:

* Workspace configuration.
* Workspace metadata.
* Workspace location.
* Active workspace state.
* Project configuration.

It supports:

* Create Workspace.
* Open Workspace.
* Save workspace configuration.
* Rename Workspace.
* Delete Workspace.
* Switch Workspace.



---

## 40.3 Workspace Lifecycle

```text id="workspace-lifecycle"
Create Workspace
       │
       ▼
Validate Location
       │
       ▼
Register Workspace
       │
       ▼
Open Workspace
       │
       ▼
Load Configuration
       │
       ▼
Start File Watcher
       │
       ▼
Discover Files
       │
       ▼
Index Workspace
       │
       ▼
Workspace Ready
```

This follows the workspace lifecycle defined in the platform architecture. 

---

## 40.4 Workspace Validation

The following validation rules apply:

* Workspace name cannot be empty.
* Workspace location must be accessible.
* Duplicate workspace names are permitted only when they refer to different directories.
* Only user-authorized workspace locations can be processed.



---

## 40.5 Active Workspace

Only the active workspace is used as the current project context.

```text id="active-workspace"
User
 │
 ▼
Active Workspace
 │
 ├── Files
 ├── Knowledge
 ├── Memory
 └── Workflow State
 │
 ▼
Project Context Manager
 │
 ▼
AI Layer
```

The architecture requires workspace isolation, and AI agents operate only within the active workspace. 

---

## 40.6 Workspace File Import

When a user imports a file:

```text id="file-import"
File Import
    │
    ▼
Validate File
    │
    ▼
Import into Workspace
    │
    ▼
Trigger Indexing
    │
    ▼
Extract Metadata
    │
    ▼
Generate Embeddings
    │
    ▼
Update Vector Database
    │
    ▼
Refresh Project Memory
```

This processing sequence is defined in the current workspace specification. 

---

## 40.7 Supported Resources

The current specification supports:

### Documents

* PDF
* DOCX
* TXT
* Markdown

### Data

* CSV
* XLSX

### Programming

* Python
* Java
* C++
* JavaScript
* TypeScript

### Images

* PNG
* JPG
* JPEG

### Presentations

* PPTX



The exact parsing depth for each format is implementation-dependent and should not be assumed beyond what the source documents specify.

---

## 40.8 Workspace Safety Rules

The platform shall enforce:

```text id="workspace-rules"
Only active workspace files → Processed
Files outside workspace     → Not accessed
Unauthorized files          → Not processed
Deleted files               → Removed from index
Modified files              → Incrementally re-indexed
User files                  → Never automatically modified
```

These rules are explicitly defined in the platform architecture. 

---

# 41. File Monitoring

## 41.1 Purpose

The File Watcher continuously monitors the active workspace for file-system changes.

It detects:

* New files.
* Modified files.
* Deleted files.

The File Watcher then triggers the appropriate indexing operation. 

---

## 41.2 File Monitoring Architecture

```text id="file-monitoring"
Active Workspace
      │
      ▼
   File Watcher
      │
 ┌────┼───────────┐
 ▼    ▼           ▼
New  Modified   Deleted
 │      │           │
 ▼      ▼           ▼
Index  Re-index   Remove
 │      │           │
 └──────┼───────────┘
        ▼
   Context Manager
```

---

## 41.3 New File

When a new supported file appears:

```text id="new-file"
New File
   │
   ▼
File Watcher
   │
   ▼
Validate Format
   │
   ▼
Parse
   │
   ▼
Metadata
   │
   ▼
Chunk
   │
   ▼
Embed
   │
   ▼
Vector Store
```

---

## 41.4 Modified File

When an existing file changes:

```text id="modified-file"
Modified File
     │
     ▼
File Watcher
     │
     ▼
Detect Change
     │
     ▼
Re-parse
     │
     ▼
Re-chunk
     │
     ▼
Regenerate Embeddings
     │
     ▼
Update Vector Index
```

Only the affected file needs to be reprocessed rather than rebuilding the entire workspace index.

This is the required incremental indexing behavior. 

---

## 41.5 Deleted File

When a file is deleted:

```text id="deleted-file"
Deleted File
     │
     ▼
File Watcher
     │
     ▼
Locate Indexed Records
     │
     ├── Remove Chunks
     ├── Remove Embeddings
     └── Update Metadata
```

The source specification explicitly requires deleted files to be removed from the semantic index. 

---

## 41.6 Unsupported File

Unsupported files should not enter the knowledge-processing pipeline.

```text id="unsupported-file"
File Detected
    │
    ▼
Format Check
    │
    ▼
Unsupported
    │
    ▼
Reject / Ignore
```

The workspace import specification states that unsupported files are rejected and corrupted files are ignored. 

---

## 41.7 Duplicate File

Duplicate imports should be detected before unnecessary indexing.

```text id="duplicate-file"
File Import
    │
    ▼
Duplicate Check
    │
 ┌──┴─────┐
 ▼        ▼
New     Duplicate
 │        │
 ▼        ▼
Index   Reject / Ignore
```

---

# 42. Document Parsing

## 42.1 Purpose

The File Parser transforms supported workspace resources into normalized information that can be processed by the knowledge pipeline.

Its responsibilities include:

* Text extraction.
* Metadata extraction.
* Content normalization.
* Format-specific processing.



---

## 42.2 Parsing Pipeline

```text id="parsing-pipeline"
Raw File
   │
   ▼
Format Detection
   │
   ▼
Parser
   │
   ├── Text
   ├── Metadata
   └── Structure
   │
   ▼
Normalized Document
   │
   ▼
Chunking
```

---

## 42.3 Normalized Document

Conceptually:

```python id="normalized-doc"
class ParsedDocument:

    file_id: str
    file_path: str
    file_type: str

    title: str | None
    metadata: dict

    text: str

    sections: list
```

The precise model is finalized in Part 9.

---

## 42.4 Metadata Extraction

Where available, metadata may include:

* Filename.
* File type.
* Title.
* Author.
* Publication information.
* Modification information.
* Workspace location.

For academic documents, publication metadata may also originate from external academic services.

The source documents establish metadata extraction as a PCM responsibility but do not mandate a more detailed metadata schema at this stage. 

---

## 42.5 Content Normalization

Extracted content should be normalized before chunking.

Normalization may include:

* Removing irrelevant formatting artifacts.
* Preserving meaningful section structure.
* Normalizing whitespace.
* Preserving source references required for traceability.

The purpose is to provide consistent input to the chunking and embedding stages.

---

## 42.6 Parsing Failure

If a file cannot be parsed:

```text id="parse-failure"
File
 │
 ▼
Parser
 │
 X
 ▼
Parsing Failure
 │
 ▼
Mark File Processing Error
```

The original user file must not be modified.

The workspace can report the processing failure to the user.

---

## 42.7 Parsing and Indexing

Parsing is only one stage of indexing:

```text id="full-indexing"
File
 │
 ▼
Parse
 │
 ▼
Metadata
 │
 ▼
Chunk
 │
 ▼
Embed
 │
 ▼
Vector Store
 │
 ▼
Project Context
```

The platform architecture defines this broader indexing pipeline. 

---

# 43. Chunking

## 43.1 Purpose

Chunking divides normalized document content into smaller units suitable for semantic indexing and retrieval.

The supplied architecture establishes document parsing followed by embedding generation and vector storage; the TDD's Part 7 explicitly includes **Chunking** as the implementation-level knowledge-processing stage.

---

## 43.2 Chunking Flow

```text id="chunking-flow"
Parsed Document
      │
      ▼
Document Structure
      │
      ▼
Chunking Strategy
      │
      ▼
Document Chunks
      │
      ▼
Embedding Engine
```

---

## 43.3 Chunk Structure

Conceptually:

```python id="chunk-model"
class DocumentChunk:

    chunk_id: str
    document_id: str

    content: str

    sequence: int

    metadata: dict
```

Metadata should retain enough information to trace the chunk back to its original document.

---

## 43.4 Chunk Traceability

A retrieved chunk should be traceable:

```text id="chunk-trace"
Workspace
   │
   ▼
File
   │
   ▼
Document
   │
   ▼
Chunk
   │
   ▼
Embedding
   │
   ▼
Retrieved Context
   │
   ▼
AI Output
```

This supports source-aware and explainable research results.

---

## 43.5 Chunking Strategy

The chunking implementation should preserve meaningful document boundaries where possible.

For example, academic papers may contain:

```text id="academic-chunks"
Abstract
Introduction
Related Work
Methodology
Results
Discussion
Limitations
Conclusion
```

The source material does not prescribe a specific chunk size or overlap value, so those values should remain implementation parameters rather than being presented as fixed architectural decisions.

---

## 43.6 Incremental Chunking

When a document is modified:

```text id="incremental-chunking"
Modified Document
      │
      ▼
Re-parse
      │
      ▼
Re-chunk affected document
      │
      ▼
Re-embed
      │
      ▼
Update Vector Store
```

The entire workspace should not need to be rebuilt.

---

# 44. Embeddings

## 44.1 Purpose

The Embedding Engine converts document chunks into semantic vector representations.

These representations are stored in the local vector database and used for semantic retrieval.

The platform architecture explicitly identifies the Embedding Engine as responsible for generating, updating, and removing embeddings. 

---

## 44.2 Embedding Flow

```text id="embedding-flow"
Document Chunk
      │
      ▼
Embedding Model
      │
      ▼
Vector
      │
      ▼
Vector Database
```

---

## 44.3 Embedding Model

The project technology baseline identifies **Sentence Transformers** as an embedding-model option. 

The implementation therefore exposes embedding generation through an abstraction rather than coupling all knowledge-processing code directly to a model implementation.

Conceptually:

```python id="embedding-interface"
class EmbeddingEngine:

    async def embed(
        self,
        text: str
    ) -> list[float]:
        ...
```

---

## 44.4 Embedding Storage

Each embedding should remain associated with its source information.

```text id="embedding-storage"
Embedding
   │
   ├── Document ID
   ├── Chunk ID
   ├── Workspace ID
   ├── Metadata
   └── Vector
```

This enables retrieved semantic results to be traced back to their source documents.

---

## 44.5 Embedding Updates

When source content changes:

```text id="embedding-update"
Old Document
      │
      ▼
Old Chunks
      │
      ▼
Old Embeddings
      │
      ▼
Remove / Replace
      │
      ▼
New Chunks
      │
      ▼
New Embeddings
```

This maintains consistency between workspace content and semantic knowledge.

---

## 44.6 Embedding Deletion

When a file is deleted:

```text id="embedding-delete"
Deleted File
     │
     ▼
Document Chunks
     │
     ▼
Associated Embeddings
     │
     ▼
Removed from Vector Store
```

This prevents deleted content from continuing to appear in retrieval results.

---

## 44.7 Vector Store Choice

The project documentation identifies **FAISS** for semantic document retrieval and also records **ChromaDB or FAISS** as an implementation choice. The architecture requires a semantic vector store rather than mandating a new architecture.  

Therefore, the TDD keeps the vector-store implementation behind the `Local Vector Database Manager` abstraction.

```text id="vector-abstraction"
Embedding Engine
       │
       ▼
Local Vector Database Manager
       │
       ├── FAISS
       └── ChromaDB
```

The exact selected implementation can be finalized as a technical decision without changing the architecture.

---

# 45. Semantic Retrieval

## 45.1 Purpose

Semantic Retrieval identifies workspace information that is relevant to an AI request.

It is the primary mechanism by which agents obtain project-specific context.

---

## 45.2 Retrieval Architecture

```text id="retrieval-architecture"
AI Agent
    │
    ▼
Context Request
    │
    ▼
Project Context Manager
    │
    ▼
Context Retrieval Engine
    │
    ▼
Query Embedding
    │
    ▼
Vector Database
    │
    ▼
Relevant Chunks
    │
    ▼
Context Builder
    │
    ▼
Agent
```

The knowledge services are responsible for semantic knowledge retrieval through the vector database. 

---

## 45.3 Retrieval Query

A retrieval request can be derived from:

* User research goal.
* Current task.
* Agent request.
* Current workflow state.
* Previous agent results.

For example:

```text id="retrieval-query"
Research Goal:
Identify gaps in privacy-preserving
federated learning.

Current Task:
Compare limitations of existing methods.

Retrieval Query:
"limitations of privacy-preserving
federated learning methods"
```

---

## 45.4 Retrieval Process

```text id="retrieval-process"
Query
 │
 ▼
Generate Query Embedding
 │
 ▼
Search Vector Index
 │
 ▼
Rank Candidate Chunks
 │
 ▼
Select Relevant Context
 │
 ▼
Attach Source Metadata
 │
 ▼
Context Package
```

The architecture specifically requires the Context Retrieval Engine to retrieve context relevant to AI requests. 

---

## 45.5 Context Retrieval and Agentic Evaluation

Semantic retrieval is also used during autonomous workflow execution.

```text id="retrieval-agentic"
Current Workflow State
        │
        ▼
Context Request
        │
        ▼
Semantic Retrieval
        │
        ▼
Relevant Evidence
        │
        ▼
Evaluator
        │
        ▼
Continue / Replan
```

The updated PCM specification explicitly requires retrieval of research evidence and previous agent outputs for autonomous workflow context. 

---

## 45.6 Retrieval Sources

The retrieval system can retrieve from:

```text id="retrieval-sources"
Workspace Documents
        │
        ├── Research Papers
        ├── Notes
        ├── Reports
        └── Other Indexed Resources

Project Memory
        │
        └── Previous Research Information

Workflow Results
        │
        └── Previous Agent Outputs
```

This enables the AI Layer to reason over both source documents and accumulated project knowledge.

---

## 45.7 Retrieval Traceability

Each retrieved context item should retain source information:

```text id="retrieval-trace"
Retrieved Chunk
    │
    ├── Workspace ID
    ├── Document ID
    ├── File Path
    ├── Chunk ID
    └── Metadata
```

This allows AI-generated research results to retain links to their supporting information.

---

## 45.8 Retrieval Failure

If semantic retrieval does not provide sufficient information:

```text id="retrieval-failure"
Context Request
      │
      ▼
Semantic Search
      │
      ▼
Insufficient Results
      │
      ▼
Evaluator
      │
      ▼
Replanning
```

For example, the Orchestration Agent may decide to invoke the Literature Search Agent again when workspace evidence is insufficient.

This directly supports the updated agentic workflow, where the Literature Search Agent may be invoked multiple times when the current evidence is inadequate. 

---

## 45.9 Semantic Retrieval Interface

Conceptually:

```python id="retrieval-interface"
class ContextRetrievalEngine:

    async def search(
        self,
        workspace_id: str,
        query: str,
        top_k: int
    ):
        ...
```

The returned objects should contain:

```text id="retrieval-result"
Chunk
Source
Metadata
Relevance Information
```

The exact persistence model is defined in Part 9.

---

# Part 7 — Workspace & Context Processing Pipeline

The complete workspace knowledge pipeline is:

```text id="complete-pipeline"
                 Workspace
                    │
                    ▼
              File Discovery
                    │
                    ▼
              Format Detection
                    │
                    ▼
              Document Parsing
                    │
                    ▼
             Metadata Extraction
                    │
                    ▼
                 Chunking
                    │
                    ▼
            Embedding Generation
                    │
                    ▼
             Vector Database
                    │
                    ▼
              Project Memory
                    │
                    ▼
             Semantic Retrieval
                    │
                    ▼
             Context Package
                    │
                    ▼
                 AI Layer
```

When the workspace changes:

```text id="incremental-pipeline"
New / Modified / Deleted File
             │
             ▼
         File Watcher
             │
             ▼
      Incremental Processing
             │
       ┌─────┼──────┐
       ▼     ▼      ▼
     Parse  Chunk  Remove
       │     │      │
       └─────┼──────┘
             ▼
         Embeddings
             │
             ▼
        Vector Update
             │
             ▼
       Context Refresh
```

The source architecture explicitly defines the workspace indexing flow as **File Discovery → Supported File Detection → Document Parsing → Metadata Extraction → Embedding Generation → Vector Database Update → Project Memory Update → Workspace Ready**. 

---

# Part 7 — Technical Summary

The implementation rules established by Part 7 are:

1. **The Project Context Manager is the central Platform Layer component for project context.**
2. **AI agents never directly access the filesystem.**
3. **Only files inside the active, user-authorized workspace are processed.**
4. **The Workspace Manager controls workspace lifecycle and metadata.**
5. **The File Watcher detects new, modified, and deleted files.**
6. **New files trigger indexing automatically.**
7. **Modified files trigger incremental re-indexing.**
8. **Deleted files are removed from the semantic index.**
9. **The File Parser extracts and normalizes document content and metadata.**
10. **Chunking converts parsed content into retrievable semantic units.**
11. **The Embedding Engine converts chunks into semantic vectors.**
12. **The Local Vector Database Manager stores and retrieves embeddings.**
13. **Semantic Retrieval supplies relevant context to agents through the PCM.**
14. **Previous agent outputs and research evidence can also become contextual information for later autonomous workflow iterations.**
15. **The vector-store implementation remains behind an abstraction and does not change the fixed architecture.**
16. **User files are never modified automatically by the indexing system.**

This keeps Part 7 aligned with the current project specification, particularly the updated PCM definition that explicitly supports **autonomous workflow context, previous agent results, and research evidence**. 

**Part 7 — Project Context & Workspace is complete.**

--- 

# Part 8 — Memory & Knowledge

This part defines the implementation-level design for the platform's **Memory Services** and **Knowledge Storage** mechanisms.

The design follows the established architecture in which agents do **not** maintain independent long-term memory. Instead, shared memory is managed by the **Platform Layer** and accessed through the **Project Context Manager**. The source architecture explicitly identifies workspace metadata, document content, structured knowledge, conversation history, agent outputs, citations, and exports as shared memory components. 

The central principle is:

> **The Platform Layer stores and retrieves knowledge and memory; the AI Layer uses that information for reasoning and execution.**

---

# 46. Project Memory

## 46.1 Purpose

Project Memory stores persistent research knowledge accumulated within a Research Workspace.

It allows information generated during one workflow or session to remain available to future workflows.

The Project Context Manager is responsible for coordinating access to this memory. The architecture explicitly requires persistent project memory and retrieval of previous agent outputs and research evidence. 

---

## 46.2 Project Memory Components

Project Memory includes:

```text id="project-memory-components"
Project Memory
│
├── Workspace Metadata
├── Research Documents
├── Paper Summaries
├── Literature Reviews
├── Research Gap Reports
├── Generated Manuscripts
├── Citation Information
├── Previous Agent Outputs
└── Research Evidence
```

These correspond to the shared-memory and context sources defined in the architecture. 

---

## 46.3 Project Memory Architecture

```text id="project-memory-architecture"
                    Project Context Manager
                             │
                             ▼
                       Memory Manager
                             │
             ┌───────────────┼────────────────┐
             ▼               ▼                ▼
       Structured        Document          Agent
        Knowledge        Repository        Outputs
             │               │                │
             └───────────────┼────────────────┘
                             ▼
                      Project Memory
```

---

## 46.4 Project Memory vs Workspace Files

Project Memory is not a replacement for the user's original files.

```text id="memory-vs-files"
User Workspace
      │
      ├── Original Files
      │
      └── Project Memory
              │
              ├── Extracted Knowledge
              ├── AI Outputs
              ├── Research Artifacts
              └── Evidence
```

The user's original research files remain in the local workspace.

Project Memory stores information derived from or associated with those resources.

---

## 46.5 Project Memory Examples

A research workflow may produce:

```text id="memory-example"
Literature Search
       │
       ▼
Selected Papers
       │
       ▼
Paper Analysis
       │
       ▼
Structured Summaries
       │
       ▼
Project Memory
```

A later workflow can retrieve those summaries rather than repeating the entire analysis.

---

## 46.6 Project Memory Access

Agents access Project Memory through the Project Context Manager:

```text id="memory-access"
Agent
  │
  ▼
Context Request
  │
  ▼
Project Context Manager
  │
  ▼
Memory Manager
  │
  ▼
Relevant Project Memory
  │
  ▼
Context Package
  │
  ▼
Agent
```

Agents do not directly query memory storage.

This maintains the Platform Layer boundary. 

---

## 46.7 Project Memory and Agentic Execution

Project Memory becomes especially important during adaptive execution.

For example:

```text id="memory-agentic"
Iteration 1
    │
    ▼
Literature Search
    │
    ▼
Results
    │
    ▼
Project Memory
    │
    ▼
Iteration 2
    │
    ▼
Research Gap Agent
```

The second iteration can use validated information produced during the first iteration.

The architecture explicitly requires previous agent outputs and research evidence to be available to autonomous workflow execution. 

---

# 47. Conversation Memory

## 47.1 Purpose

Conversation Memory stores relevant interactions between the researcher and the system.

It allows the system to preserve conversational context when it is required for subsequent research operations.

Conversation history is explicitly defined as one of the shared memory components. 

---

## 47.2 Conversation Memory Contents

Conversation Memory may contain:

```text id="conversation-memory"
User Request
Assistant Response
User Instructions
User Feedback
Research Goal
Clarifications
Workflow References
Relevant Decisions
```

Not every historical message must be injected into every agent context.

---

## 47.3 Conversation Memory Architecture

```text id="conversation-flow"
User
 │
 ▼
Conversation
 │
 ▼
Conversation Memory
 │
 ▼
Project Context Manager
 │
 ▼
Relevant Conversation Context
 │
 ▼
Target Agent
```

---

## 47.4 Context Selection

The complete conversation history should not automatically be sent to every agent.

Instead:

```text id="conversation-selection"
Conversation History
       │
       ▼
Relevance Selection
       │
       ▼
Relevant Messages
       │
       ▼
Context Package
```

This follows the established context-isolation principle that agents receive only the information required for their assigned task. 

---

## 47.5 Conversation Context Example

Suppose the user says:

```text id="conversation-example"
"Use IEEE style for this research project."
```

That preference may become relevant to the Citation Agent later.

The system can retrieve the relevant conversation context rather than supplying the entire conversation.

```text id="conversation-retrieval"
Citation Task
     │
     ▼
Context Request
     │
     ▼
Conversation Memory
     │
     ▼
Relevant Instruction:
"Use IEEE style"
     │
     ▼
Citation Agent
```

---

## 47.6 Conversation Memory and Workspace

Conversation Memory is associated with the appropriate research workspace/session where applicable.

```text id="conversation-workspace"
Workspace
   │
   ├── Project Memory
   ├── Conversation Memory
   └── Workflow State
```

This prevents unrelated project conversations from becoming automatic context for another workspace.

---

# 48. Context Cache

## 48.1 Purpose

The Context Cache temporarily stores recently retrieved or frequently used context.

Its purpose is to reduce repeated retrieval and processing during a workflow.

The architecture identifies cache management as a platform capability used by agents such as the Literature Search Agent. 

---

## 48.2 Cache vs Persistent Memory

These are different mechanisms.

| Component              | Purpose                          | Lifetime                     |
| ---------------------- | -------------------------------- | ---------------------------- |
| Project Memory         | Persistent research knowledge    | Long-term                    |
| Conversation Memory    | User/system interaction history  | Persistent/session-dependent |
| Context Cache          | Frequently/recently used context | Temporary                    |
| Vector Knowledge Store | Semantic document retrieval      | Persistent                   |

---

## 48.3 Context Cache Architecture

```text id="cache-architecture"
Agent Context Request
        │
        ▼
   Context Manager
        │
        ▼
     Cache Check
        │
   ┌────┴─────┐
   ▼          ▼
 Cache Hit   Cache Miss
   │          │
   ▼          ▼
 Return    Retrieve from
 Context   Memory / Vector Store
              │
              ▼
          Store in Cache
              │
              ▼
          Return Context
```

---

## 48.4 Cache Contents

The cache may contain:

* Recently retrieved document chunks.
* Frequently used project context.
* Previous agent results required by the current workflow.
* Recently generated context packages.
* Repeated academic search results where appropriate.

The cache should contain references and derived context rather than becoming the authoritative source of project data.

---

## 48.5 Cache Authority

The rule is:

```text id="cache-authority"
Persistent Storage = Source of Truth
Cache              = Temporary Optimization
```

If cached information conflicts with the current persistent state, the persistent state takes precedence.

---

## 48.6 Cache Invalidation

Cache entries must be invalidated when their source information becomes stale.

For example:

```text id="cache-invalidation"
Document Modified
      │
      ▼
File Watcher
      │
      ▼
Re-index Document
      │
      ▼
Invalidate Related Cache
      │
      ▼
Generate Updated Context
```

Similarly, deleted documents must not remain available through stale cached context.

---

## 48.7 Cache and Workspace Changes

The cache lifecycle follows the workspace indexing lifecycle:

```text id="cache-workspace"
New File
   → Index
   → Cache may be populated

Modified File
   → Re-index
   → Invalidate affected cache

Deleted File
   → Remove index
   → Invalidate affected cache
```

This ensures that temporary context does not contradict the current workspace.

---

## 48.8 Cache and Agentic Workflow

During an iterative workflow:

```text id="cache-agentic"
Iteration 1
   │
   ▼
Retrieve Context
   │
   ▼
Cache
   │
   ▼
Iteration 2
   │
   ▼
Reuse Context where still valid
```

The cache improves efficiency but does not control the workflow.

The Orchestration Agent remains responsible for deciding what action should happen next.

---

# 49. Knowledge Storage

## 49.1 Purpose

Knowledge Storage provides persistent storage for information used by the research system.

The architecture separates storage responsibilities from AI reasoning. The Platform Layer manages persistent storage, while agents interact with it through platform services. 

---

## 49.2 Knowledge Storage Architecture

```text id="knowledge-storage"
                  Platform Layer
                       │
             ┌─────────┼─────────┐
             ▼         ▼         ▼
         PostgreSQL  Vector DB  Workspace
             │         │         │
             ▼         ▼         ▼
        Structured   Semantic   Original
        Knowledge    Knowledge   Files
```

The exact database schemas are defined later in **Part 9 — Database & Data Models**.

---

## 49.3 Structured Knowledge

Structured knowledge includes artifacts such as:

* Paper summaries.
* Literature reviews.
* Research gap reports.
* Generated outlines.
* Citation information.
* Research findings.
* Agent-generated research artifacts.

The shared-memory architecture explicitly identifies structured knowledge as a persistent memory component. 

---

## 49.4 Document Knowledge

Parsed document content is stored separately from original user files.

```text id="document-storage"
Original File
     │
     ▼
Document Parser
     │
     ▼
Parsed Document
     │
     ▼
Document Repository
     │
     ├── Chunks
     └── Metadata
```

Embeddings derived from these chunks are stored in the semantic vector store.

---

## 49.5 Agent Output Storage

Important agent outputs are persisted so they can be reused in later workflow iterations.

```text id="agent-output-storage"
Agent
 │
 ▼
Validated Output
 │
 ▼
Agent Output Repository
 │
 ├── Result
 ├── Evidence
 ├── Sources
 └── Metadata
```

The architecture explicitly identifies an **Agent Output Repository** as a shared-memory component. 

---

## 49.6 Citation Storage

Citation-related information may be stored in the Citation Repository.

It can contain:

```text id="citation-storage"
Citation
├── Source Metadata
├── Authors
├── Title
├── Venue
├── Year
├── DOI
└── Citation Format Information
```

This allows citation information to be reused across writing and publication tasks.

---

## 49.7 Export Storage

Generated reports and exported documents are represented in the Export Repository.

```text id="export-storage"
Generated Artifact
      │
      ▼
Export Repository
      │
      ▼
Workspace / Export Location
```

The shared-memory architecture explicitly includes an Export Repository. 

---

## 49.8 Knowledge Storage and Source of Truth

Different information types have different authoritative locations:

```text id="source-truth"
Original User Files
        ↓
Local Workspace = Source of Truth

Structured Research Artifacts
        ↓
Persistent Repository = Source of Truth

Semantic Embeddings
        ↓
Vector Database = Retrieval Representation

Context Cache
        ↓
Temporary Optimization
```

The cache must therefore never become the authoritative source of research information.

---

## 49.9 Knowledge Storage Access

AI agents do not directly access these storage systems.

```text id="knowledge-access"
AI Agent
    │
    ▼
Project Context Manager
    │
    ├── Memory Services
    ├── Knowledge Services
    └── Storage Services
            │
            ▼
       Persistent Storage
```

This preserves the architecture's storage abstraction. 

---

# 50. Memory Lifecycle

## 50.1 Purpose

Memory Lifecycle defines how information enters, changes, persists, becomes stale, and is removed from the system.

The lifecycle applies to:

* Project Memory.
* Conversation Memory.
* Context Cache.
* Agent Outputs.
* Structured Knowledge.
* Semantic Knowledge.

---

## 50.2 General Memory Lifecycle

```text id="memory-lifecycle"
Create / Import
       │
       ▼
Process
       │
       ▼
Validate
       │
       ▼
Persist
       │
       ▼
Retrieve
       │
       ▼
Reuse
       │
       ├──────────────► Update
       │
       └──────────────► Expire / Delete
```

---

## 50.3 Project Memory Lifecycle

```text id="project-memory-lifecycle"
Research Information
       │
       ▼
Agent / Workspace Processing
       │
       ▼
Validation
       │
       ▼
Project Memory
       │
       ▼
Future Context Retrieval
       │
       ▼
Reuse / Update
```

Project Memory persists across sessions where the underlying project remains available.

---

## 50.4 Agent Output Lifecycle

```text id="agent-output-lifecycle"
Agent Execution
      │
      ▼
Output Validation
      │
      ├── Invalid → Retry / Replan
      │
      ▼
Validated Output
      │
      ▼
Agent Output Repository
      │
      ▼
Future Workflow Context
```

This enables later agents and later iterations to use previously validated results.

---

## 50.5 Document Memory Lifecycle

```text id="document-memory-lifecycle"
File Added
   │
   ▼
Parse
   │
   ▼
Chunk
   │
   ▼
Embed
   │
   ▼
Store
   │
   ▼
Retrieve
```

If modified:

```text id="document-modified-lifecycle"
File Modified
     │
     ▼
Re-parse
     │
     ▼
Re-chunk
     │
     ▼
Re-embed
     │
     ▼
Update Storage
```

If deleted:

```text id="document-delete-lifecycle"
File Deleted
     │
     ▼
Remove Indexed Content
     │
     ▼
Remove Embeddings
     │
     ▼
Invalidate Related Cache
```

This is consistent with the incremental indexing architecture. 

---

## 50.6 Conversation Memory Lifecycle

```text id="conversation-lifecycle"
User Interaction
      │
      ▼
Conversation Record
      │
      ▼
Persist
      │
      ▼
Relevant Retrieval
      │
      ▼
Context Package
```

Only relevant conversation information should be injected into an agent's context.

---

## 50.7 Context Cache Lifecycle

The cache has a shorter lifecycle:

```text id="cache-lifecycle"
Context Retrieved
      │
      ▼
Cache
      │
      ├── Reused → Continue
      │
      ├── Stale → Invalidate
      │
      └── Expired → Remove
```

The exact TTL/eviction policy is an implementation parameter and is not fixed by the architecture documents.

---

## 50.8 Memory Consistency

Memory consistency follows this priority:

```text id="memory-consistency"
Current User / Workspace State
             │
             ▼
Persistent Project Knowledge
             │
             ▼
Previous Validated Results
             │
             ▼
Context Cache
```

The system must not allow stale cache information to override newer persistent information.

---

## 50.9 Memory During Replanning

Replanning does not erase existing validated knowledge.

```text id="memory-replanning"
Plan v1
  │
  ▼
Agent Results
  │
  ▼
Project Memory
  │
  ▼
Evaluation
  │
  ▼
Plan v2
  │
  ├── Reuse Existing Knowledge
  │
  └── Acquire Additional Knowledge
```

This is important for the adaptive workflow because the system can expand its investigation without repeating work unnecessarily.

---

## 50.10 Memory and Workspace Recovery

The system persists important workflow and project state so that an unexpected application shutdown does not automatically discard completed work.

The established recovery flow is:

```text id="memory-recovery"
Application Shutdown
        │
        ▼
Persisted Workflow State
        │
        ▼
Application Restart
        │
        ▼
Load Workspace
        │
        ▼
Load Workflow State
        │
        ▼
Validate Last Completed Task
        │
        ▼
Resume / Restart Safely
```

The architecture specifically requires the system to avoid automatically repeating a successfully persisted task. 

---

# Part 8 — Memory & Knowledge Architecture

The complete implementation is:

```text id="part8-complete"
                         AI Layer
                            │
                            ▼
                  Project Context Manager
                            │
             ┌──────────────┼──────────────┐
             ▼              ▼              ▼
        Memory Services  Knowledge       Workspace
                         Services        Services
             │              │              │
       ┌─────┼─────┐        │              │
       ▼     ▼     ▼        ▼              ▼
    Project Conversation Cache       Original Files
    Memory    Memory
       │
       └──────────────┬───────────────┐
                      ▼               ▼
              Structured Storage   Vector Storage
                      │               │
                      └───────┬───────┘
                              ▼
                       Context Retrieval
                              │
                              ▼
                        Context Package
                              │
                              ▼
                           AI Agents
```

The platform therefore maintains a clear distinction between **persistent knowledge**, **conversation history**, **temporary context**, and **semantic retrieval data**.

---

# Part 8 — Technical Summary

The implementation rules established by Part 8 are:

1. **Project Memory is persistent research knowledge associated with the workspace.**
2. **Agents do not maintain independent long-term memory.**
3. **Shared memory is managed by Platform Layer services.**
4. **The Project Context Manager provides the controlled access point to memory.**
5. **Conversation Memory preserves relevant user-system interaction history.**
6. **Agents receive only relevant conversation context rather than the entire history by default.**
7. **Context Cache is temporary and exists only as a performance optimization.**
8. **Persistent storage remains the source of truth; cache contents are not authoritative.**
9. **Structured knowledge includes summaries, literature reviews, research gaps, manuscripts, citations, and other validated research artifacts.**
10. **Agent outputs can be persisted and reused by later workflow iterations.**
11. **Document-derived knowledge follows the workspace indexing lifecycle.**
12. **Modified documents trigger reprocessing and stale context invalidation.**
13. **Deleted documents are removed from semantic knowledge and related cached context.**
14. **Replanning preserves previously validated knowledge instead of resetting the entire workflow.**
15. **Workflow and memory persistence support recovery after unexpected shutdown.**
16. **AI agents remain independent of the underlying storage technology.**

This is aligned with the existing SAD/AAS/TDD architecture: **Platform Layer manages context, memory, state, and storage; the Orchestration Agent decides what to do; specialized agents perform research tasks.** 

**Part 8 — Memory & Knowledge is complete.**

--- 

# Part 9 — Database & Data Models

This part defines the implementation-level persistence design for the **Agentic AI Research Assistant**.

The database architecture remains fixed:

```text
                         Platform Layer
                              │
                 ┌────────────┴────────────┐
                 ▼                         ▼
            PostgreSQL                Vector Database
          Structured Data            Semantic Data
                 │                         │
                 ▼                         ▼
       Users / Workspaces /          Chunks / Embeddings /
       Workflows / Memory            Semantic Retrieval
```

The original research files remain in the user's selected workspace and are **not** owned by PostgreSQL. PostgreSQL is the authoritative store for structured application and workflow data, while the vector database handles semantic retrieval. 

---

# 51. PostgreSQL Design

## 51.1 Purpose

PostgreSQL is the primary relational database for structured and transactional information.

The application accesses PostgreSQL through **SQLAlchemy**, and schema changes are managed using **Alembic**. 

```text
FastAPI
   │
   ▼
Service Layer
   │
   ▼
Repository Layer
   │
   ▼
SQLAlchemy
   │
   ▼
PostgreSQL
```

Agents do not directly access PostgreSQL. 

---

## 51.2 PostgreSQL Responsibilities

PostgreSQL stores:

* Users.
* Workspaces.
* Files.
* Documents.
* Document metadata.
* Conversations.
* Messages.
* Workflows.
* Plans.
* Tasks.
* Agent executions.
* Evaluations.
* Checkpoints.
* Project memory.
* Appropriate system configuration metadata.



---

## 51.3 Data PostgreSQL Does Not Own

PostgreSQL is **not** the primary store for:

```text
Original Research Files
        ↓
User's Local Workspace

Embedding Vectors
        ↓
Vector Database

Semantic Retrieval Index
        ↓
Vector Database
```

This separation is an explicit persistence rule. 

---

## 51.4 Relational Schema Overview

The primary relational model is:

```text
User
 │
 └──< Workspace
          │
          ├──< File
          │      │
          │      └──< Document
          │              │
          │              └──< DocumentChunk
          │
          ├──< Conversation
          │      │
          │      └──< Message
          │
          ├──< Workflow
          │      │
          │      ├──< Plan
          │      ├──< Task
          │      ├──< AgentRun
          │      ├──< Evaluation
          │      └──< Checkpoint
          │
          └──< ProjectMemory
```

This is the database relationship structure established in the current TDD baseline. 

---

## 51.5 User Table

Table:

```text
users
```

| Field           | Type      | Description     |
| --------------- | --------- | --------------- |
| `id`            | UUID      | Primary key     |
| `email`         | VARCHAR   | User email      |
| `password_hash` | VARCHAR   | Hashed password |
| `name`          | VARCHAR   | Display name    |
| `is_active`     | BOOLEAN   | Account status  |
| `created_at`    | TIMESTAMP | Creation time   |
| `updated_at`    | TIMESTAMP | Last update     |

Constraints:

```text
id     → PRIMARY KEY
email  → UNIQUE
```

Passwords must never be stored in plaintext. 

---

## 51.6 Workspace Table

Table:

```text
workspaces
```

| Field        | Type      | Description           |
| ------------ | --------- | --------------------- |
| `id`         | UUID      | Primary key           |
| `owner_id`   | UUID      | User reference        |
| `name`       | VARCHAR   | Workspace name        |
| `root_path`  | TEXT      | Authorized local path |
| `status`     | VARCHAR   | Workspace status      |
| `created_at` | TIMESTAMP | Creation time         |
| `updated_at` | TIMESTAMP | Last update           |

Relationship:

```text
users
  │
  └──< workspaces
```

`owner_id` references `users.id`.

The `root_path` represents the authorized local workspace boundary. 

---

## 51.7 File Table

Table:

```text
files
```

The file table tracks files discovered inside a workspace.

Conceptually:

| Field           | Type      | Description                |
| --------------- | --------- | -------------------------- |
| `id`            | UUID      | Primary key                |
| `workspace_id`  | UUID      | Workspace reference        |
| `relative_path` | TEXT      | Path relative to workspace |
| `filename`      | VARCHAR   | File name                  |
| `extension`     | VARCHAR   | File extension             |
| `file_type`     | VARCHAR   | Classified type            |
| `status`        | VARCHAR   | Processing/indexing status |
| `created_at`    | TIMESTAMP | Record creation            |
| `updated_at`    | TIMESTAMP | Last update                |

The file record represents metadata about the user's local file; it does **not** mean PostgreSQL stores the original file itself.

---

## 51.8 Document Table

The `documents` table represents parsed document information associated with a discovered file.

Conceptually:

```text
File
 │
 └──< Document
          │
          └──< DocumentChunk
```

The document record can maintain:

* File reference.
* Parsed-document metadata.
* Document type.
* Processing status.
* Parsing information.
* Timestamps.

The exact field set can be finalized during implementation without changing the architecture.

---

## 51.9 Document Chunk Table

The `document_chunks` table represents chunked document content.

Conceptually:

| Field         | Purpose                         |
| ------------- | ------------------------------- |
| `id`          | Chunk identifier                |
| `document_id` | Parent document                 |
| `content`     | Chunk content                   |
| `sequence`    | Chunk ordering                  |
| `metadata`    | Section/page/source information |
| `created_at`  | Creation time                   |

The chunk record provides the authoritative relational representation associated with the corresponding vector entry.

---

## 51.10 Conversation Tables

Conversation data is represented through:

```text
conversations
messages
```

Relationship:

```text
Workspace
   │
   └──< Conversation
            │
            └──< Message
```

Conversation Memory is workspace/user scoped, consistent with the memory architecture. 

---

## 51.11 Workflow Tables

Workflow persistence is represented through:

```text
workflows
plans
tasks
agent_runs
evaluations
checkpoints
```

Relationship:

```text
Workflow
   │
   ├──< Plan
   ├──< Task
   ├──< AgentRun
   ├──< Evaluation
   └──< Checkpoint
```

This structure supports the adaptive execution model defined in Part 6.

---

## 51.12 Project Memory Table

Project Memory is persisted in PostgreSQL.

It is associated with a workspace:

```text
Workspace
    │
    └──< ProjectMemory
```

Project Memory may contain information such as:

* Important research findings.
* Research objectives.
* Identified research gaps.
* Important papers.
* User-defined notes.
* Research decisions.
* Generated research artifacts.

The memory specification explicitly defines Project Memory as workspace-scoped. 

---

## 51.13 SQLAlchemy Model Structure

The ORM models are organized as:

```text
models/

├── user.py
├── workspace.py
├── file.py
├── document.py
├── chunk.py
├── conversation.py
├── message.py
├── workflow.py
├── plan.py
├── task.py
├── agent_run.py
├── evaluation.py
├── checkpoint.py
└── memory.py
```

This structure is defined in the existing TDD. 

---

## 51.14 Example SQLAlchemy Relationship

Conceptually:

```python
class Workspace(Base):

    id = Column(UUID, primary_key=True)

    owner_id = Column(
        ForeignKey("users.id"),
        nullable=False
    )

    name = Column(String, nullable=False)

    root_path = Column(Text, nullable=False)
```

Relationships may expose:

```text
workspace.files
workspace.workflows
workspace.conversations
workspace.memories
```



---

## 51.15 Transactions

Related workflow updates should be performed transactionally.

For example, completing an agent task may involve:

```text
Transaction
│
├── Update Task
├── Create Agent Run Result
├── Create Evaluation
├── Update Workflow State
└── Create Checkpoint
│
▼
COMMIT
```

If an operation fails:

```text
ROLLBACK
```

This prevents partially persisted workflow state. 

---

## 51.16 Alembic Migrations

Schema changes are managed through Alembic.

```text
migrations/
│
├── versions/
│   ├── 001_initial_schema.py
│   ├── 002_workflow_tables.py
│   ├── 003_memory_tables.py
│   └── ...
│
└── env.py
```

Each schema change should:

1. Create a migration.
2. Be reviewed.
3. Be tested.
4. Support upgrade.
5. Support downgrade where practical.



---

# 52. Vector Database Design

## 52.1 Purpose

The Vector Database stores semantic representations of document content and supports semantic retrieval.

The current detailed TDD specifies **ChromaDB as the initial vector store**. Earlier project material mentions FAISS, while the architecture keeps the vector-store implementation behind an abstraction. For this fixed TDD baseline, **ChromaDB is the current implementation choice**. 

---

## 52.2 Vector Database Architecture

```text
Document Chunk
      │
      ▼
Embedding Provider
      │
      ▼
Embedding Vector
      │
      ▼
ChromaDB
      │
      ▼
Semantic Retrieval
```

---

## 52.3 Workspace Scoping

Collections can be organized around workspace-scoped research content.

Conceptually:

```text
Chroma
│
├── Workspace A
│    └── research_documents
│
├── Workspace B
│    └── research_documents
│
└── ...
```

The exact physical collection strategy can remain an implementation detail. 

---

## 52.4 Vector Document

Each vector entry contains:

```text
Vector ID
Chunk ID
Embedding
Content
Metadata
```

Example metadata:

```json
{
  "workspace_id": "ws-001",
  "document_id": "doc-001",
  "file_id": "file-001",
  "section": "Methodology",
  "page_start": 4,
  "page_end": 5
}
```



---

## 52.5 Vector Search Flow

```text
Agent Context Request
       │
       ▼
Embedding Provider
       │
       ▼
Query Vector
       │
       ▼
ChromaDB
       │
       ▼
Top-K Chunks
       │
       ▼
Project Context Manager
       │
       ▼
Agent
```

The vector database should return identifiers and metadata sufficient to reconstruct authoritative chunk information. 

---

## 52.6 Vector Storage Authority

The vector database is the authoritative store for the **semantic retrieval representation**, but not for the original document.

```text
Original File
     ↓
Local Workspace

Document Chunk
     ↓
PostgreSQL

Embedding / Semantic Index
     ↓
ChromaDB
```

This separation follows the persistence architecture.

---

## 52.7 PostgreSQL–Vector Consistency

The two stores can temporarily become inconsistent.

Example:

```text
PostgreSQL
   ✓ File exists

Vector Store
   ✗ Embedding missing
```

The indexing system must be capable of detecting and repairing this condition. 

---

## 52.8 Indexing Reconciliation

A reconciliation process can verify:

```text
File
 ↓
Document
 ↓
Chunks
 ↓
Vectors
```

If a vector is missing:

```text
Missing Vector
      │
      ▼
Re-embed Chunk
      │
      ▼
Store Vector
```

This protects semantic retrieval consistency.

---

## 52.9 Vector Deletion

When a workspace or document is deleted from the application index:

```text
Document
   │
   ▼
Document Chunks
   │
   ▼
Vector Entries
   │
   ▼
Remove
```

Workspace deletion therefore requires coordinated deletion of:

```text
PostgreSQL Records
Vector Entries
Cached Context
Workspace Registration
```

The original local files are deleted only if the user explicitly requests deletion of the actual workspace directory. 

---

# 53. Entity Models

## 53.1 Purpose

Entity Models define the primary objects represented by the persistence layer.

The main entities are:

```text
User
Workspace
File
Document
DocumentChunk
Conversation
Message
Workflow
Plan
Task
AgentRun
Evaluation
Checkpoint
ProjectMemory
```

These correspond to the existing ORM model structure. 

---

## 53.2 User Entity

```text
User
├── id
├── email
├── password_hash
├── name
├── is_active
├── created_at
└── updated_at
```

Relationship:

```text
User
  │
  └──< Workspace
```

---

## 53.3 Workspace Entity

```text
Workspace
├── id
├── owner_id
├── name
├── root_path
├── status
├── created_at
└── updated_at
```

Relationships:

```text
Workspace
│
├──< Files
├──< Conversations
├──< Workflows
└──< ProjectMemory
```

---

## 53.4 File Entity

The File entity represents a discovered workspace file.

```text
File
├── id
├── workspace_id
├── relative_path
├── filename
├── extension
├── file_type
├── status
└── timestamps
```

It references the original local file rather than duplicating the entire project directory into PostgreSQL.

---

## 53.5 Document Entity

```text
Document
├── id
├── file_id
├── metadata
├── processing_status
└── timestamps
```

Relationship:

```text
File
 │
 └──< Document
```

---

## 53.6 DocumentChunk Entity

```text
DocumentChunk
├── id
├── document_id
├── content
├── sequence
├── metadata
└── timestamps
```

Relationship:

```text
Document
 │
 └──< DocumentChunk
```

The chunk has a corresponding semantic representation in ChromaDB.

---

## 53.7 Conversation and Message Entities

```text
Conversation
├── id
├── workspace_id
└── metadata

Message
├── id
├── conversation_id
├── role
├── content
└── timestamps
```

Relationship:

```text
Conversation
     │
     └──< Message
```

---

## 53.8 ProjectMemory Entity

```text
ProjectMemory
├── id
├── workspace_id
├── memory_type
├── content
├── metadata
└── timestamps
```

Project Memory is workspace-scoped. 

---

# 54. Workflow Models

## 54.1 Purpose

Workflow Models represent the state and history of adaptive agentic execution.

The workflow model must support:

* Goals.
* Plans.
* Tasks.
* Agent executions.
* Evaluations.
* Checkpoints.
* Iterations.
* Replanning.

---

## 54.2 Workflow Entity

Conceptually:

```text
Workflow
├── id
├── workspace_id
├── goal
├── status
├── current_plan_id
├── iteration
├── created_at
└── updated_at
```

---

## 54.3 Workflow Status

A workflow may use states such as:

```text
PENDING
PLANNING
RUNNING
EVALUATING
REPLANNING
PAUSED
COMPLETED
CANCELLED
FAILED
```

The exact final enumeration can be standardized during implementation.

---

## 54.4 Plan Entity

A Workflow can contain multiple plan versions:

```text
Workflow
   │
   ├── Plan v1
   │
   ├── Plan v2
   │
   └── Plan v3
```

Conceptually:

```text
Plan
├── id
├── workflow_id
├── version
├── objective
├── success_criteria
├── status
└── timestamps
```

This supports the replanning model defined in Part 6.

---

## 54.5 Task Entity

A Plan contains executable tasks.

```text
Task
├── id
├── plan_id
├── objective
├── status
├── priority
├── dependencies
├── required_capabilities
└── timestamps
```

The task represents **what needs to be done**, not which specific agent must perform it.

This distinction is important because agent selection is dynamic.

---

## 54.6 Task Dependency Model

Tasks can form dependency relationships.

Example:

```text
Task A ───────┐
              ▼
Task B ─────► Task D
              ▲
Task C ───────┘
```

A, B, and C may execute independently while D waits for their required results.

This supports conditional and parallel execution.

---

## 54.7 Workflow Evaluation

The Evaluation entity records the assessment of workflow progress.

```text
Evaluation
├── id
├── workflow_id
├── iteration
├── goal_completed
├── progress_score
├── unmet_criteria
├── recommendations
└── timestamps
```

The Evaluator uses this information to determine whether to continue, complete, or replan.

---

## 54.8 Checkpoint Entity

Checkpoints provide recoverable workflow boundaries.

```text
Checkpoint
├── id
├── workflow_id
├── iteration
├── state_snapshot
├── created_at
└── status
```

The architecture explicitly requires important workflow boundaries to be checkpointed and interrupted workflows to be recoverable. 

---

## 54.9 Workflow State vs Project Memory

These are deliberately different.

### Workflow State

Answers:

> **What is happening in the current research workflow?**

Example:

```text
Current Task = Research Gap
Iteration = 2
Status = Evaluating
```

### Project Memory

Answers:

> **What has the system learned or stored about this research project?**

Example:

```text
Important Gap:
Existing approaches have limited evaluation on...
```

Therefore:

```text
Workflow State ≠ Project Memory
```

This distinction is explicitly established in the current TDD. 

---

# 55. Agent Execution Models

## 55.1 Purpose

Agent Execution Models persist the runtime history of specialized-agent execution.

They provide traceability between:

```text
Workflow
   ↓
Task
   ↓
Agent
   ↓
Execution
   ↓
Result
   ↓
Evaluation
```

---

## 55.2 AgentRun Entity

The primary execution entity is:

```text
AgentRun
├── id
├── workflow_id
├── task_id
├── agent_id
├── agent_version
├── status
├── input_reference
├── output_reference
├── error
├── started_at
└── completed_at
```

The exact implementation fields can be refined when the Agent Execution API is finalized.

---

## 55.3 Agent Run Lifecycle

```text
Task Selected
     │
     ▼
Agent Selected
     │
     ▼
AgentRun Created
     │
     ▼
RUNNING
     │
     ├──────────────┐
     ▼              ▼
 COMPLETED        FAILED
     │              │
     ▼              ▼
 Evaluation      Retry /
                 Replan
```

---

## 55.4 Agent Version Tracking

The execution record should retain the agent version used.

Example:

```text
Agent:
LiteratureSearchAgent

Version:
1.0

Execution:
run-001
```

This allows later debugging and reproducibility when an agent implementation changes.

---

## 55.5 Agent Input

The AgentRun should be associated with the execution input:

```text
AgentRun
   │
   ├── Workflow ID
   ├── Task ID
   ├── Agent ID
   ├── Context Reference
   └── Input Reference
```

Large context payloads do not necessarily need to be duplicated into every relational record; references can be used where appropriate.

---

## 55.6 Agent Output

After successful execution:

```text
Agent
 │
 ▼
Agent Result
 │
 ▼
Output Validation
 │
 ▼
Persist AgentRun Result
```

Important results can also be persisted into Project Memory when they represent reusable project knowledge.

---

## 55.7 Agent Execution Failure

Failures are persisted as part of the execution history.

```text
AgentRun
   │
   ▼
FAILED
   │
   ├── Error information
   ├── Failure metadata
   └── Timestamp
```

The Orchestration Agent then determines whether to:

* Retry.
* Select another compatible agent.
* Replan.
* Continue with partial results.
* Fail the workflow.

This is consistent with the project's fault-tolerance design. 

---

## 55.8 Agent Execution and Evaluation

An agent execution and workflow evaluation are separate entities.

```text
AgentRun
    │
    ▼
Agent Result
    │
    ▼
Evaluation
```

The distinction is:

```text
AgentRun
"What did the agent execute and return?"

Evaluation
"What does that result mean for the research goal?"
```

This preserves the adaptive workflow architecture.

---

## 55.9 Agent Execution and Checkpoint

When an important task completes:

```text
Transaction
│
├── Update Task
├── Create Agent Run Result
├── Create Evaluation
├── Update Workflow State
└── Create Checkpoint
│
▼
COMMIT
```

This ensures that workflow state, execution results, evaluation, and recovery state remain consistent. 

---

# Part 9 — Final Data Architecture

The complete persistence model is:

```text
                         Platform Layer
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
     PostgreSQL          Vector Database      File System
          │                   │                   │
          │                   │                   │
          ▼                   ▼                   ▼
      Structured          Embeddings          Original
       Metadata          Semantic Chunks       Research
      and State          and Retrieval           Files
          │                   │
          ├─────────┐         │
          │         │         │
          ▼         ▼         ▼
      Workflow    Memory   Semantic
       State      Data     Knowledge
          │         │         │
          └─────────┼─────────┘
                    ▼
          Project Context Manager
                    │
                    ▼
               Context Package
                    │
                    ▼
                 AI Layer
```

---

# Part 9 — Technical Summary

The implementation rules established by Part 9 are:

1. **PostgreSQL is the authoritative store for structured application and workflow data.**
2. **SQLAlchemy is used as the relational database access layer.**
3. **Alembic manages schema migrations.**
4. **Original research files remain in the user's local workspace.**
5. **ChromaDB is the current initial vector-store implementation.**
6. **Vector storage is responsible for semantic retrieval, not authoritative document storage.**
7. **Vector entries retain identifiers and metadata that allow them to be traced back to authoritative document chunks.**
8. **Workspace, document, workflow, memory, and execution data are workspace-scoped where applicable.**
9. **Workflow state, project memory, and conversation memory are distinct data concepts.**
10. **Plans are versioned to support adaptive replanning.**
11. **Tasks represent required capabilities/objectives rather than permanently binding a task to a specific agent.**
12. **Agent runs record execution history, status, agent identity, and version.**
13. **Evaluations record workflow-level progress rather than merely agent output validity.**
14. **Checkpoints provide recoverable workflow boundaries.**
15. **Workflow state transitions involving tasks, executions, evaluations, and checkpoints should be transactionally consistent.**
16. **PostgreSQL and the vector database can temporarily become inconsistent, so reconciliation is required.**
17. **Deleting a workspace requires coordinated cleanup of PostgreSQL records, vector entries, cached context, and workspace registration.**
18. **Deleting a workspace registration must not silently delete the user's original local research files.**
19. **Agents never directly access PostgreSQL or the vector database.**
20. **The persistence design does not change the fixed five-layer architecture.**

These rules are directly aligned with the current database TDD baseline and the established architecture invariants.  

**Part 9 — Database & Data Models is complete.**

--- 

# Part 10 — API Specification

This part defines the implementation-level API contract between the **Tauri + React desktop application** and the **FastAPI backend**.

The API is the external application boundary. It does not replace the internal Service Layer, Agent Runtime, or Platform Layer interfaces. The request flow remains:

```text
Tauri + React
      │
      │ HTTP / JSON
      ▼
   FastAPI API
      │
      ▼
Application Services
      │
      ├── Workflow Services
      ├── Project Context Manager
      ├── Agent Runtime
      └── Repositories
```

The existing TDD establishes REST-style APIs, JSON request/response formats, UUID-based identifiers, workspace-scoped operations, asynchronous workflow execution, and the rule that the frontend does not directly access databases or execute specialized agents. 

---

# 56. API Design Principles

## 56.1 REST-Style API

The backend exposes REST-style HTTP endpoints.

The API uses standard HTTP methods:

```text
GET     → Retrieve
POST    → Create / Trigger operation
DELETE  → Delete
```

The API is organized around resources rather than exposing internal Python classes directly.

---

## 56.2 API Versioning

All application endpoints use:

```text
/api/v1
```

Development base URL:

```text
http://localhost:8000/api/v1
```

Example:

```http
GET /api/v1/workspaces
```

Versioning allows future API changes without immediately breaking the desktop application. 

---

## 56.3 JSON Communication

Requests and responses use JSON wherever appropriate.

Example:

```json
{
  "workspace_id": "ws-001",
  "goal": "Identify research gaps in federated learning."
}
```

This provides a consistent communication format between React/TypeScript and FastAPI/Python.

---

## 56.4 UUID-Based Resource Identification

Application resources use UUID-based identifiers.

Examples:

```text
user_id
workspace_id
file_id
document_id
workflow_id
task_id
execution_id
conversation_id
```

This prevents the API from relying on sequential database identifiers as external resource identifiers.

---

## 56.5 Request Validation

Incoming API requests are validated before reaching application services.

```text
HTTP Request
     │
     ▼
FastAPI Router
     │
     ▼
Pydantic Validation
     │
     ▼
Application Service
```

Invalid requests are rejected before business processing.

---

## 56.6 Structured Error Responses

API errors use a consistent structured format.

Conceptually:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request",
    "details": {}
  }
}
```

The API must not expose internal stack traces, database errors, or sensitive implementation details.

---

## 56.7 Workspace-Scoped Operations

Research resources are associated with a workspace.

For example:

```text
/workspaces/{workspace_id}/files
/workspaces/{workspace_id}/indexing
/workflows/{workflow_id}
```

The backend must verify that the authenticated user has permission to access the referenced workspace.

---

## 56.8 Asynchronous Workflow Execution

Long-running research operations must not remain inside a single blocking HTTP request.

The established flow is:

```text
POST /research
      │
      ▼
Create Workflow
      │
      ▼
Return workflow_id
      │
      └──────────────► Background Agentic Execution
```

This is necessary because research workflows may involve multiple agents, external APIs, LLM calls, document retrieval, multiple iterations, and replanning. 

---

## 56.9 No Direct Agent Execution from Frontend

The frontend should not tell the backend:

```text
"Execute LiteratureSearchAgent."
```

Instead it provides a **research goal**:

```text
"Identify research gaps in federated learning."
```

Then:

```text
Research Goal
     │
     ▼
Research API
     │
     ▼
Orchestrator
     │
     ▼
Dynamic Planning
     │
     ▼
Dynamic Agent Selection
```

This preserves the agentic architecture.

The existing API design explicitly states that the Research API must not force the client to define an agent sequence. 

---

## 56.10 No Direct Database Access

The frontend never communicates directly with:

```text
PostgreSQL
Vector Database
```

The correct path is:

```text
React
  ↓
FastAPI
  ↓
Service
  ↓
Repository / Platform Service
  ↓
Storage
```

This maintains the architecture established in Parts 3 and 9.

---

# 57. Workspace APIs

Workspace APIs manage the research project selected by the user.

The API resource structure includes:

```text
/api/v1
│
├── /workspaces
├── /files
└── /documents
```

The existing API specification defines workspace creation, listing, retrieval, deletion, indexing, file access, and document access. 

---

## 57.1 Create Workspace

```http
POST /api/v1/workspaces
```

### Request

```json
{
  "name": "Federated Learning Research",
  "root_path": "/path/to/project"
}
```

### Response

```json
{
  "id": "ws-001",
  "name": "Federated Learning Research",
  "root_path": "/path/to/project",
  "status": "INDEXING"
}
```

The backend validates the workspace path before registering the workspace. 

---

## 57.2 List Workspaces

```http
GET /api/v1/workspaces
```

### Response

```json
{
  "items": [
    {
      "id": "ws-001",
      "name": "Federated Learning Research",
      "status": "READY"
    }
  ]
}
```

Only workspaces accessible to the authenticated user are returned.

---

## 57.3 Get Workspace

```http
GET /api/v1/workspaces/{workspace_id}
```

### Response

```json
{
  "id": "ws-001",
  "name": "Federated Learning Research",
  "root_path": "/path/to/project",
  "status": "READY",
  "created_at": "...",
  "updated_at": "..."
}
```

---

## 57.4 Delete Workspace Registration

```http
DELETE /api/v1/workspaces/{workspace_id}
```

This removes the application-level workspace registration and associated application data according to the deletion policy.

**It must not automatically delete the user's actual local project files.** 

---

## 57.5 Workspace Indexing Status

The desktop application needs to monitor workspace indexing.

```http
GET /api/v1/workspaces/{workspace_id}/indexing
```

### Response

```json
{
  "status": "EMBEDDING",
  "files_total": 142,
  "files_processed": 87,
  "documents_indexed": 81,
  "chunks_indexed": 12450,
  "errors": 2
}
```

This allows the React UI to display indexing progress.

---

## 57.6 Trigger Workspace Indexing

```http
POST /api/v1/workspaces/{workspace_id}/index
```

### Response

```json
{
  "status": "INDEXING_STARTED"
}
```

The endpoint triggers indexing asynchronously instead of blocking until the entire workspace has been processed. 

---

## 57.7 File API

Files are exposed as workspace resources.

### List Files

```http
GET /api/v1/workspaces/{workspace_id}/files
```

Optional filters:

```text
?status=COMPLETED
?file_type=PDF
?path=papers/
```

### Response

```json
{
  "items": [
    {
      "id": "file-001",
      "relative_path": "papers/paper1.pdf",
      "filename": "paper1.pdf",
      "file_type": "PDF",
      "status": "COMPLETED"
    }
  ]
}
```



---

## 57.8 Get File Metadata

```http
GET /api/v1/files/{file_id}
```

### Response

```json
{
  "id": "file-001",
  "workspace_id": "ws-001",
  "relative_path": "papers/paper1.pdf",
  "filename": "paper1.pdf",
  "extension": ".pdf",
  "size_bytes": 1245000,
  "status": "COMPLETED"
}
```

---

## 57.9 File Content

The application should not transfer entire project files through the API merely because an agent requires context.

The **Project Context Manager** controls document retrieval.

For explicit user viewing, a controlled content endpoint may be provided:

```http
GET /api/v1/files/{file_id}/content
```

The response may contain parsed content or another controlled representation rather than unrestricted filesystem access. 

---

## 57.10 Document API

Parsed document information can be retrieved using:

```http
GET /api/v1/documents/{document_id}
```

### Response

```json
{
  "id": "doc-001",
  "file_id": "file-001",
  "title": "Federated Learning for Healthcare",
  "document_type": "PDF",
  "page_count": 12
}
```

---

## 57.11 Document Sections

```http
GET /api/v1/documents/{document_id}/sections
```

### Response

```json
{
  "items": [
    {
      "heading": "Introduction",
      "page_start": 1,
      "page_end": 2
    },
    {
      "heading": "Methodology",
      "page_start": 3,
      "page_end": 6
    }
  ]
}
```

The API exposes parsed document information without bypassing the Project Context Manager's controlled retrieval mechanism. 

---

# 58. Research APIs

## 58.1 Purpose

The Research API represents a **user-level research request**.

It is deliberately designed around the research goal rather than a predetermined agent sequence.

```text
User
 │
 ▼
Research API
 │
 ▼
Research Service
 │
 ▼
Workflow Service
 │
 ▼
Orchestrator
 │
 ▼
Agentic Workflow
```

The source specification explicitly states that a research request does not directly execute a particular agent. 

---

## 58.2 Create Research Request

```http
POST /api/v1/research
```

### Request

```json
{
  "workspace_id": "ws-001",
  "goal": "Identify research gaps in federated learning for healthcare."
}
```

### Response

```json
{
  "workflow_id": "wf-001",
  "status": "CREATED"
}
```

The API returns quickly while the workflow executes asynchronously. 

---

## 58.3 Research Request Options

Additional workflow constraints may be supplied.

```json
{
  "workspace_id": "ws-001",
  "goal": "Identify research gaps in federated learning.",
  "constraints": [
    "Focus on papers from recent years"
  ],
  "max_iterations": 10
}
```

These parameters become part of the initial workflow state. 

---

## 58.4 Research Request Lifecycle

```text
React
 │
 │ POST /api/v1/research
 ▼
Research Router
 │
 ▼
Pydantic Validation
 │
 ▼
ResearchService
 │
 ▼
WorkflowService
 │
 ▼
Persist Workflow
 │
 ▼
Start Orchestrator
 │
 ▼
Return workflow_id
 │
 ▼
React
```

This keeps the HTTP request short while allowing the agentic workflow to continue independently. 

---

## 58.5 Research API Does Not Define Agent Order

The request must **not** contain:

```json
{
  "agents": [
    "literature_search",
    "paper_analysis",
    "research_gap"
  ]
}
```

Instead, the user provides the goal and optional constraints.

The Orchestrator determines:

* Which tasks are required.
* Which agents are appropriate.
* Whether additional tasks are required.
* Whether tasks can execute in parallel.
* Whether replanning is required.

This is essential to preserve the updated agentic architecture.

---

## 58.6 Conversation API

The user-facing research assistant can also initiate research through the Conversation API.

### Create Conversation

```http
POST /api/v1/conversations
```

### Request

```json
{
  "workspace_id": "ws-001",
  "title": "Federated Learning Research"
}
```

### Send Message

```http
POST /api/v1/conversations/{conversation_id}/messages
```

### Request

```json
{
  "content": "Find the major research gaps in this project."
}
```

### Response

```json
{
  "message_id": "msg-001",
  "workflow_id": "wf-002",
  "status": "PROCESSING"
}
```

The message may therefore initiate an agentic research workflow. 

---

## 58.7 Conversation Retrieval

```http
GET /api/v1/conversations/{conversation_id}
```

and:

```http
GET /api/v1/conversations/{conversation_id}/messages
```

These endpoints provide the frontend with conversation state while the underlying memory remains managed by the Platform Layer. 

---

# 59. Workflow APIs

## 59.1 Purpose

The Workflow API is the primary API for monitoring and controlling long-running agentic execution.

```text
React
 │
 ▼
Workflow API
 │
 ▼
Workflow Service
 │
 ▼
Workflow State / Orchestrator
```

---

## 59.2 Create Workflow

A workflow can be created through:

```http
POST /api/v1/workflows
```

However, the primary user-facing research flow is normally:

```http
POST /api/v1/research
```

which creates the workflow from a research goal.

---

## 59.3 Get Workflow

```http
GET /api/v1/workflows/{workflow_id}
```

### Response

```json
{
  "id": "wf-001",
  "workspace_id": "ws-001",
  "goal": "Identify research gaps...",
  "status": "RUNNING",
  "iteration": 2,
  "current_task": "research_gap"
}
```



---

## 59.4 Get Workflow Tasks

```http
GET /api/v1/workflows/{workflow_id}/tasks
```

### Response

```json
{
  "items": [
    {
      "id": "task-001",
      "objective": "Search relevant literature",
      "status": "COMPLETED"
    },
    {
      "id": "task-002",
      "objective": "Analyze papers",
      "status": "COMPLETED"
    },
    {
      "id": "task-003",
      "objective": "Identify research gaps",
      "status": "RUNNING"
    }
  ]
}
```

This exposes workflow progress without exposing internal orchestration implementation details.

---

## 59.5 Get Workflow Plan

```http
GET /api/v1/workflows/{workflow_id}/plan
```

### Response

```json
{
  "version": 2,
  "objective": "Identify research gaps",
  "tasks": [
    {
      "id": "task-001",
      "objective": "Search literature"
    },
    {
      "id": "task-002",
      "objective": "Analyze papers"
    }
  ]
}
```

The version field is important because the agentic workflow can replan and produce a new plan version. 

---

## 59.6 Get Workflow Results

```http
GET /api/v1/workflows/{workflow_id}/results
```

### Response

```json
{
  "status": "COMPLETED",
  "results": [
    {
      "task_id": "task-001",
      "type": "literature_search",
      "data": {}
    },
    {
      "task_id": "task-002",
      "type": "paper_analysis",
      "data": {}
    },
    {
      "task_id": "task-003",
      "type": "research_gap",
      "data": {}
    }
  ]
}
```



---

## 59.7 Pause Workflow

```http
POST /api/v1/workflows/{workflow_id}/pause
```

### Response

```json
{
  "workflow_id": "wf-001",
  "status": "PAUSED"
}
```



---

## 59.8 Resume Workflow

```http
POST /api/v1/workflows/{workflow_id}/resume
```

### Response

```json
{
  "workflow_id": "wf-001",
  "status": "RUNNING"
}
```



---

## 59.9 Cancel Workflow

```http
POST /api/v1/workflows/{workflow_id}/cancel
```

### Response

```json
{
  "workflow_id": "wf-001",
  "status": "CANCELLED"
}
```



---

## 59.10 Retry Workflow

The API design includes:

```http
POST /api/v1/workflows/{workflow_id}/retry
```

This is intended for retrying an appropriate failed workflow operation rather than blindly restarting the entire research process.

The exact retry behavior is handled by the Workflow Service and orchestration/runtime layer.

---

## 59.11 Workflow Events

The desktop application can monitor workflow events.

```http
GET /api/v1/workflows/{workflow_id}/events
```

The source design identifies **Server-Sent Events (SSE)** as a possible implementation for streaming workflow progress. 

Possible events include:

```text
workflow.started
plan.created
task.started
agent.started
agent.completed
evaluation.completed
workflow.replanned
workflow.completed
workflow.failed
```

---

## 59.12 Event Example

```text
event: task.started

data:
{
  "task_id": "task-003",
  "objective": "Identify research gaps"
}
```

The React application can use these events to update workflow monitoring UI in real time. 

---

## 59.13 Workflow API and Agentic Behavior

The Workflow API exposes **state and control**, not the internal decision-making process.

The frontend can see:

```text
Current Plan
Current Task
Status
Iteration
Results
Events
```

It does not decide:

```text
Which agent runs next
Which task should be created
Whether to replan
Whether evidence is sufficient
```

Those decisions remain inside the Orchestration Agent and workflow runtime.

---

# 60. Agent Execution APIs

## 60.1 Purpose

The Agent API exposes controlled information about registered agents and their execution state.

It is **not** intended to turn the frontend into an agent controller.

The current API specification explicitly states that the frontend should generally not directly execute specialized agents. The Agent API is primarily useful for agent status, registry information, debugging/development, and administrative inspection. 

---

## 60.2 List Registered Agents

```http
GET /api/v1/agents
```

### Response

```json
{
  "items": [
    {
      "id": "literature_search_agent",
      "name": "Literature Search Agent",
      "version": "1.0",
      "enabled": true
    },
    {
      "id": "paper_analysis_agent",
      "name": "Paper Analysis Agent",
      "version": "1.0",
      "enabled": true
    }
  ]
}
```



---

## 60.3 Agent Information

An agent resource may expose information such as:

```text
Agent ID
Name
Version
Capabilities
Enabled Status
```

The API should expose operational metadata rather than internal prompts or private implementation details.

---

## 60.4 Agent Execution Boundary

The correct execution path is:

```text
Research Goal
     │
     ▼
Research API
     │
     ▼
Orchestrator
     │
     ▼
Task
     │
     ▼
Agent Selector
     │
     ▼
Agent Execution Engine
     │
     ▼
Specialized Agent
```

Not:

```text
React
  │
  ▼
POST /agents/literature-search/execute
```

The second approach would bypass the agentic orchestration architecture.

---

## 60.5 Agent Execution Records

Agent execution information is persisted as part of workflow execution.

The underlying model is:

```text
Workflow
   │
   ▼
Task
   │
   ▼
AgentRun
   │
   ▼
Agent Result
   │
   ▼
Evaluation
```

The frontend can obtain relevant execution information through workflow APIs rather than directly controlling the execution engine.

---

## 60.6 Agent Execution Status

Where execution information is exposed, statuses may include:

```text
PENDING
INITIALIZING
RUNNING
COMPLETED
FAILED
```

These correspond to the execution lifecycle defined in Parts 5 and 9.

---

## 60.7 Agent Execution Traceability

Execution records should be associated with:

```text
workflow_id
task_id
agent_id
agent_version
execution_id
```

This allows the system to trace:

```text
Research Goal
     ↓
Workflow
     ↓
Plan
     ↓
Task
     ↓
Selected Agent
     ↓
Agent Execution
     ↓
Result
```

---

## 60.8 Agent Failure Through API

Agent failures are represented through workflow state rather than requiring the frontend to handle internal agent exceptions.

```text
Agent Failure
     │
     ▼
Execution Engine
     │
     ▼
Orchestrator
     │
     ├── Retry
     ├── Alternative Agent
     ├── Replan
     └── Workflow Failure
     │
     ▼
Workflow API
     │
     ▼
React UI
```

This preserves the adaptive execution architecture.

---

# Part 10 — API Request/Execution Architecture

The complete API interaction model is:

```text
┌─────────────────────────────┐
│       Tauri + React         │
│                             │
│ Workspace                   │
│ Research                    │
│ Workflow Monitoring         │
│ Conversation                │
└──────────────┬──────────────┘
               │
          HTTP / JSON
               │
               ▼
┌─────────────────────────────┐
│          FastAPI            │
│                             │
│ Auth                        │
│ Workspace                   │
│ Files                       │
│ Documents                   │
│ Research                    │
│ Workflows                   │
│ Agents                      │
│ Conversations               │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│    Application Services     │
└──────────────┬──────────────┘
               │
       ┌───────┴────────┐
       ▼                ▼
 Platform           AI Layer
 Services           Orchestrator
       │                │
       ▼                ▼
 Storage          Agent Runtime
```

---

# Part 10 — Technical Summary

The API implementation rules are:

1. **FastAPI is the external backend boundary for the desktop application.**
2. **All application endpoints use `/api/v1`.**
3. **Communication uses JSON request/response structures.**
4. **Resources use UUID-based identifiers.**
5. **Incoming requests are explicitly validated.**
6. **Errors use structured responses.**
7. **Operations are workspace-scoped and authorization-controlled.**
8. **The frontend never directly accesses PostgreSQL or the vector database.**
9. **Long-running research workflows execute asynchronously.**
10. **The Research API accepts a research goal rather than a fixed agent sequence.**
11. **The Orchestration Agent determines the required tasks and agents.**
12. **The Workflow API exposes workflow state, plans, tasks, results, events, and user controls.**
13. **Workflow plans can be versioned because the agentic system supports replanning.**
14. **SSE may be used to stream workflow events to the desktop UI.**
15. **The Agent API provides registry/status information and does not bypass orchestration.**
16. **Specialized agents are not directly executed by the frontend.**
17. **Agent execution remains controlled by the Agent Execution Engine.**
18. **Agent execution records remain associated with workflow/task/agent identifiers.**
19. **Conversation APIs provide the user-facing research interaction layer.**
20. **The API layer does not contain agent reasoning or business logic; those responsibilities remain in the Service and AI Layers.**

This keeps Part 10 consistent with the fixed architecture and with the existing API specification in the TDD source.  

**Part 10 — API Specification is complete.**

--- 

# Part 11 — Security & Reliability

This part defines the implementation-level security and reliability mechanisms for the Agentic AI Research Assistant.

The security design follows the established **security-by-design** architecture: protect research data, isolate workspaces, secure communication, prevent unauthorized modification of user files, and protect authentication credentials and API keys. 

The reliability design follows the established graceful-degradation model: failures are detected, classified, retried where appropriate, recovered where possible, and exposed to the user as structured failures or partial results rather than causing the entire application to fail. 

---

# 61. Authentication

## 61.1 Purpose

Authentication verifies the identity of the user before protected application resources are accessed.

The architecture defines an **Authentication Service** and **Session Manager** between the Presentation Layer and the protected application functionality. 

```text
Researcher
    │
    ▼
Tauri + React
    │
    ▼
Authentication Service
    │
    ▼
Session Manager
    │
    ▼
Authenticated Request
    │
    ▼
FastAPI
```

---

## 61.2 Authentication Technology

The technology baseline allows:

```text
JWT / Session-based Authentication
```

as the authentication mechanism. 

The architecture therefore keeps authentication behind an `AuthenticationService` abstraction.

```python
class AuthenticationService:

    async def authenticate(
        self,
        credentials
    ):
        ...

    async def validate_token(
        self,
        token
    ):
        ...

    async def logout(
        self,
        session
    ):
        ...
```

The precise JWT/session implementation remains an implementation detail and does not alter the architecture.

---

## 61.3 Login Flow

```text
User
 │
 ▼
Login UI
 │
 ▼
POST /api/v1/auth/login
 │
 ▼
Authentication Service
 │
 ▼
Validate Credentials
 │
 ├── Invalid → Authentication Error
 │
 ▼
Create Session / Token
 │
 ▼
Return Authentication Result
 │
 ▼
React State
```

---

## 61.4 Password Handling

User passwords must not be stored as plaintext.

The PostgreSQL user model contains a `password_hash` field, and credentials are handled through the authentication service. 

Conceptually:

```text
Password
   │
   ▼
Password Hashing
   │
   ▼
password_hash
   │
   ▼
PostgreSQL
```

Authentication verifies the supplied credentials against the stored hash.

---

## 61.5 Token / Session Validation

Protected API requests follow:

```text
HTTP Request
     │
     ▼
Authentication Middleware / Dependency
     │
     ▼
Validate Token / Session
     │
 ┌───┴────┐
 ▼        ▼
Valid    Invalid
 │        │
 ▼        ▼
Service  HTTP 401
```

The backend request lifecycle explicitly places authentication before request validation and service execution. 

---

## 61.6 Authentication Failure

Invalid credentials or authentication information result in:

```text
HTTP 401 Unauthorized
```

The backend exception strategy explicitly defines authentication errors as HTTP 401. 

The frontend should display a descriptive authentication error rather than an internal exception.

---

## 61.7 Logout

Logout invalidates the user's active authentication state.

```text
User
 │
 ▼
Logout
 │
 ▼
Session Manager
 │
 ▼
Invalidate Session / Authentication State
 │
 ▼
Unauthenticated
```

The React application then clears its authentication state.

---

# 62. Authorization

## 62.1 Purpose

Authentication answers:

> Who is the user?

Authorization answers:

> Is this user allowed to access this resource?

Authorization is therefore applied **after authentication and before protected business operations**.

---

## 62.2 Authorization Flow

```text
Request
  │
  ▼
Authentication
  │
  ▼
Authenticated User
  │
  ▼
Authorization Check
  │
 ├── Denied → HTTP 403
 │
 ▼
Service Layer
```

The backend defines authorization errors as HTTP 403. 

---

## 62.3 Workspace Authorization

A workspace request must verify that the authenticated user has access to that workspace.

Example:

```text
GET /api/v1/workspaces/{workspace_id}
```

Processing:

```text
Request
 │
 ▼
Authenticate User
 │
 ▼
Find Workspace
 │
 ▼
Check Owner / Permission
 │
 ├── Not Allowed → 403
 │
 ▼
Return Workspace
```

---

## 62.4 Resource Authorization

Authorization applies not only to workspaces but also to resources associated with them.

```text
User
 │
 ▼
Workspace
 │
 ├── Files
 ├── Documents
 ├── Conversations
 ├── Workflows
 └── Project Memory
```

A user authorized for one workspace must not automatically gain access to another workspace's resources.

---

## 62.5 Authorization and AI Agents

AI agents inherit the authorization boundary of the active workflow/workspace.

The agent must not receive context belonging to another user's workspace.

```text
Authenticated User
       │
       ▼
Authorized Workspace
       │
       ▼
Workflow
       │
       ▼
Context Package
       │
       ▼
Agent
```

This follows the architecture's workspace isolation requirement. 

---

## 62.6 Unauthorized Access

If the user is authenticated but lacks permission:

```text
HTTP 403 Forbidden
```

The API should return a structured error without exposing private information about the protected resource.

---

# 63. Workspace Isolation

## 63.1 Purpose

Workspace isolation ensures that research data belonging to one project cannot accidentally become available to another project.

The architecture explicitly requires:

* Workspace metadata isolation.
* Project-memory isolation.
* AI access only to the active workspace.
* Controlled access to project files. 

---

## 63.2 Isolation Model

```text
User
 │
 ├── Workspace A
 │     ├── Files
 │     ├── Memory
 │     ├── Conversations
 │     └── Workflow State
 │
 └── Workspace B
       ├── Files
       ├── Memory
       ├── Conversations
       └── Workflow State
```

Information from A must not automatically appear in B.

---

## 63.3 Workspace ID Propagation

Workspace identity must remain available throughout processing.

```text
API Request
    │
    ▼
workspace_id
    │
    ▼
Service Layer
    │
    ▼
Project Context Manager
    │
    ▼
Memory / Knowledge Services
    │
    ▼
Repositories / Vector DB
```

This allows storage and retrieval operations to enforce workspace boundaries.

---

## 63.4 File-System Isolation

The application only processes files inside the authorized workspace root.

```text
Workspace Root
│
├── papers/
├── notes/
├── datasets/
└── outputs/
```

Files outside that boundary are not automatically accessed by the Platform Layer.

The architecture also explicitly states that the Orchestration Agent does not directly access the filesystem or modify project files. 

---

## 63.5 Vector Isolation

Semantic retrieval must also remain workspace-scoped.

```text
Query
 │
 ▼
Workspace ID
 │
 ▼
Vector Search
 │
 ▼
Only Matching Workspace Context
```

A semantic query from Workspace A must not return chunks belonging to Workspace B.

---

## 63.6 Memory Isolation

Project Memory follows the same boundary:

```text
Workspace A
    │
    └── Project Memory A

Workspace B
    │
    └── Project Memory B
```

Memory access is mediated through Platform Layer services rather than direct agent access. The memory access policy defines persistent storage as Platform Layer managed. 

---

## 63.7 Cross-Workspace Protection

The system must reject attempts such as:

```text
Authenticated User
       │
       ▼
Workspace A Workflow
       │
       X
       │
Request Workspace B Context
```

unless explicit authorization exists.

Version 1 is primarily workspace-owner based, so cross-workspace access is denied by default.

---

# 64. API Security

## 64.1 Purpose

API Security protects communication between the desktop application and FastAPI backend.

The frontend communicates with the backend through REST APIs, and the established frontend/backend design uses HTTPS for communication. 

```text
Tauri + React
      │
      │ HTTPS / REST
      ▼
FastAPI Backend
```

---

## 64.2 Request Security Pipeline

Every protected request follows:

```text
Client Request
      │
      ▼
HTTPS
      │
      ▼
Authentication
      │
      ▼
Authorization
      │
      ▼
Request Validation
      │
      ▼
Service Layer
      │
      ▼
Response
```

This extends the established backend request lifecycle. 

---

## 64.3 Input Validation

FastAPI/Pydantic validation is applied before business logic.

```text
Incoming JSON
      │
      ▼
Pydantic Schema
      │
 ┌────┴────┐
 ▼         ▼
Valid     Invalid
 │         │
 ▼         ▼
Service   HTTP 400
```

The backend defines validation errors as HTTP 400. 

---

## 64.4 Sensitive Credentials

The system must not embed:

* Database credentials.
* Authentication secrets.
* LLM API keys.
* Academic API keys.

inside application source code.

Configuration is loaded through environment configuration during application startup. 

---

## 64.5 API Key Protection

External service credentials remain on the backend.

```text
React
   │
   X API Key
   │
   ▼
FastAPI
   │
   ▼
External Service
```

The frontend should never need direct access to LLM or academic API credentials.

---

## 64.6 Error Information

Internal exception details must not be exposed directly to the client.

Instead:

```text
Internal Exception
       │
       ▼
Central Exception Handler
       │
       ├── Log Detailed Error
       │
       └── Return Safe API Error
```

The backend explicitly uses centralized exception handling and logs exceptions before returning responses. 

---

## 64.7 API Error Mapping

| Condition              | HTTP Response |
| ---------------------- | ------------: |
| Invalid request        |           400 |
| Authentication failure |           401 |
| Authorization failure  |           403 |
| Resource not found     |           404 |
| Internal failure       |           500 |

External API failures may additionally trigger retry/fallback processing rather than immediately becoming an internal server error. 

---

## 64.8 API Logging

Security-relevant events should be logged, including:

* Authentication events.
* API requests.
* Authorization failures.
* Errors.
* Agent execution status.
* External service interactions.

The architecture defines centralized logging for these events. 

Sensitive credentials and secrets must not be written into logs.

---

# 65. Failure Recovery

## 65.1 Purpose

Failure Recovery allows the system to continue operating when individual agents, platform services, external services, or storage operations fail.

The system is explicitly designed for graceful degradation rather than treating every component failure as a complete application failure. 

---

## 65.2 General Recovery Model

```text
Failure Detected
       │
       ▼
Identify Failure Type
       │
       ▼
Retry Operation
       │
   ┌───┴────┐
   ▼        ▼
Success   Failure
   │        │
   ▼        ▼
Continue  Partial Recovery
             │
             ▼
         Notify User
```

This is the established failure-recovery workflow. 

---

## 65.3 Agent Failure

If an AI agent fails:

1. Retry execution once.
2. Validate context availability.
3. Notify the Orchestration Agent.
4. Continue with partial workflow when appropriate.
5. Record the failure in execution logs.



```text
Agent
 │
 ▼
Failure
 │
 ▼
Retry Once
 │
 ├── Success → Continue
 │
 └── Failure
       │
       ▼
Orchestrator
       │
       ├── Alternative Agent
       ├── Replan
       ├── Partial Result
       └── Fail Workflow
```

---

## 65.4 Platform Service Failure

If a Platform Layer service fails:

```text
Platform Service
      │
      ▼
Failure
      │
      ▼
Retry
      │
      ├── Success → Continue
      │
      ▼
Reload Cached Project Information
      │
      ▼
Retry Context Retrieval
      │
      ▼
Notify User if Recovery Fails
```

This recovery behavior is explicitly defined for Platform Layer failures. 

---

## 65.5 External Service Failure

External services include:

* LLM providers.
* Academic literature APIs.
* Embedding services.

If an external service fails:

```text
External API Failure
       │
       ▼
Retry
       │
       ├── Success → Continue
       │
       ▼
Alternative Provider
       │
       ├── Available → Continue
       │
       ▼
Use Locally Available Information
       │
       ▼
Inform User of Limitations
```

The architecture explicitly supports retries, alternative providers where available, and continuation using locally available information. 

---

## 65.6 Partial Workflow Completion

The system should not discard successful work simply because a later task fails.

Example:

```text
Literature Search       ✓
Paper Analysis          ✓
Literature Review       ✓
Research Gap            ✗
```

The system may return:

```text
Completed Results
+
Incomplete Task
+
Failure Information
+
Recommended Next Action
```

The architecture explicitly requires successfully completed outputs to remain available when complete execution is not possible. 

---

## 65.7 Workflow Checkpoint Recovery

Persistent checkpoints support recovery after interruptions.

```text
Workflow
   │
   ▼
Checkpoint
   │
   ▼
Failure / Shutdown
   │
   ▼
Restart
   │
   ▼
Restore State
   │
   ▼
Resume from Safe Point
```

The system should use persisted workflow state to avoid automatically repeating tasks that were already successfully persisted.

---

## 65.8 Storage Failure

If storage access fails:

```text
Storage Failure
      │
      ▼
Preserve In-Memory State Where Possible
      │
      ▼
Prevent Data Corruption
      │
      ▼
Report Failure
```

The architecture explicitly defines these requirements for storage failures. 

---

## 65.9 Failure Logging

Each failure should record sufficient information for diagnosis:

```text
Failure
├── Component
├── Workflow ID
├── Task ID
├── Agent ID where applicable
├── Failure Type
├── Timestamp
└── Recovery Action
```

The architecture requires failures to be recorded in execution logs. 

---

# 66. Data Protection

## 66.1 Purpose

Data Protection ensures that research files, metadata, semantic knowledge, credentials, and workflow information are stored and processed according to their defined security boundaries.

The architecture separates persistent data into three primary categories. 

---

## 66.2 Data Storage Separation

| Data Type          | Storage           |
| ------------------ | ----------------- |
| Research Files     | Local File System |
| Metadata           | PostgreSQL        |
| Semantic Knowledge | Vector Database   |



This separation is maintained throughout the implementation.

---

## 66.3 Research File Protection

Original research files remain in the user's workspace.

The application must:

* Access only authorized workspace files.
* Avoid modifying user files automatically.
* Avoid silently deleting original research files.
* Maintain workspace boundaries.

The architecture explicitly states that the Orchestration Agent cannot directly access or modify project files. 

---

## 66.4 Database Protection

PostgreSQL is accessible only through the backend.

```text
React
  │
  X
  │
PostgreSQL

FastAPI
  │
  ▼
SQLAlchemy
  │
  ▼
PostgreSQL
```

Database credentials are supplied through environment configuration.

The database security design also requires parameterized SQL through SQLAlchemy, restricted backend-only access, avoidance of sensitive logging, and separate credentials for development/test environments. 

---

## 66.5 Vector Database Protection

The Vector Database follows the same workspace boundary.

```text
Workspace A
   │
   ▼
Workspace-A Vector Data

Workspace B
   │
   ▼
Workspace-B Vector Data
```

Semantic retrieval must always include the appropriate workspace context.

---

## 66.6 Credential Protection

Sensitive values include:

```text
Database Credentials
Authentication Secrets
LLM API Keys
Academic API Keys
Embedding Service Credentials
```

These must be stored through configuration/environment mechanisms and must not be embedded in source code. 

---

## 66.7 Token Protection

Authentication tokens/session credentials must be handled by the authentication mechanism and not exposed unnecessarily to application components.

The frontend authentication state should contain only what is required to communicate with the backend.

---

## 66.8 Logging Protection

Logs must not contain:

```text
Passwords
API Keys
Authentication Secrets
```

Where sensitive research content is involved, logging should be limited to the metadata required for debugging and monitoring.

The architecture supports centralized logging of authentication events, workspace operations, agent execution, API requests, external service interactions, errors, and exports. 

---

## 66.9 Data Deletion

Deleting a workspace requires coordinated cleanup:

```text
Delete Workspace
       │
       ├── PostgreSQL Records
       ├── Vector Entries
       ├── Cached Context
       └── Workspace Registration
```

The actual local research files should only be deleted if the user explicitly requests deletion of the workspace directory. 

---

## 66.10 Data Retention

The initial retention model is:

* Active workspace data remains until deleted.
* Workflow history remains associated with the workspace.
* Conversation history remains until deleted.
* Checkpoints may be periodically cleaned after workflow completion.
* Temporary cache data may expire.

Retention periods can be made configurable in a future implementation. 

---

## 66.11 Backup Considerations

For the student implementation, local database backups may be used.

Important persistent information includes:

* Workflow state.
* Project memory.
* Metadata.
* Conversations.

Original research documents remain in the user's workspace and should be backed up externally where appropriate. 

---

# Part 11 — Complete Security & Reliability Flow

The complete protected execution path is:

```text
                         User
                           │
                           ▼
                    Tauri + React
                           │
                           ▼
                    HTTPS / REST
                           │
                           ▼
                  Authentication
                           │
                    ┌──────┴──────┐
                    ▼             ▼
                 Valid          Invalid
                    │             │
                    ▼             ▼
              Authorization     HTTP 401
                    │
              ┌─────┴─────┐
              ▼           ▼
           Allowed       Denied
              │           │
              ▼           ▼
        Request Validation HTTP 403
              │
              ▼
         Service Layer
              │
       ┌──────┴─────────┐
       ▼                ▼
  AI Layer         Platform Layer
       │                │
       │          ┌─────┴──────┐
       │          ▼            ▼
       │       PostgreSQL   Vector DB
       │
       ▼
  Agent Execution
       │
       ▼
   Failure Check
       │
  ┌────┼───────────────┐
  ▼    ▼               ▼
Retry Replan      Partial Result
  │    │               │
  └────┴───────────────┘
           │
           ▼
     Persist Result
           │
           ▼
      Return Safely
```

---

# Part 11 — Technical Summary

The implementation rules established by Part 11 are:

1. **Authentication is handled by a dedicated Authentication Service and Session Manager.**
2. **JWT/session-based authentication is supported by the technology baseline.**
3. **Passwords are stored only as hashes.**
4. **Authentication occurs before protected service execution.**
5. **Authorization verifies access to workspaces and their associated resources.**
6. **Unauthorized authenticated requests return HTTP 403.**
7. **Authentication failures return HTTP 401.**
8. **Each workspace has an isolated project context, memory, workflow state, and semantic knowledge boundary.**
9. **AI agents only receive context from the authorized active workspace.**
10. **The filesystem boundary prevents unauthorized access outside the workspace.**
11. **Frontend-to-backend communication uses the REST API over HTTPS.**
12. **API requests are validated before reaching business logic.**
13. **API keys, database credentials, authentication secrets, and other sensitive configuration are not embedded in source code.**
14. **Database access is restricted to the backend and performed through SQLAlchemy.**
15. **Internal exception details are logged server-side but are not exposed directly to clients.**
16. **Agent failures are retried once and can then trigger alternative execution, replanning, partial completion, or workflow failure.**
17. **Platform failures can trigger cache recovery and context-retrieval retries.**
18. **External service failures can trigger retries and alternative providers where available.**
19. **Successful partial workflow results are preserved when full execution cannot complete.**
20. **Checkpoints and persistent state support workflow recovery.**
21. **Research files, PostgreSQL metadata, and vector knowledge remain separate storage categories.**
22. **Workspace deletion removes coordinated application/indexed data but does not silently delete original local research files.**
23. **Sensitive information is excluded from logs.**
24. **Retention and cleanup rules distinguish persistent project data from temporary cache data.**
25. **The security and reliability mechanisms do not introduce a new architectural layer or change the fixed architecture.**

This keeps Part 11 aligned with the established **five-layer architecture**, the workspace-isolation model, the agentic failure-recovery strategy, and the current TDD security architecture.  

**Part 11 — Security & Reliability is complete.**

--- 

# Part 12 — Testing & Deployment

This part defines the implementation-level testing and deployment approach for the **Agentic AI Research Assistant**.

The design is aligned with the locked **SAD v2.0** and the TDD technology baseline. The TDD identifies **Pytest** for backend testing and **React Testing Library** for frontend testing. It also defines Tauri + React + TypeScript for the desktop application, FastAPI + Python for the backend, PostgreSQL for structured persistence, and ChromaDB initially for semantic retrieval. 

The SAD identifies testing and deployment as architectural concerns while keeping detailed implementation decisions inside the TDD. 

> **Important:** The base documents specify the testing tools and deployment direction, but they do not prescribe exact coverage percentages, CI/CD products, container orchestration, or production infrastructure. Those details are therefore kept as implementation options rather than presented as already-fixed architectural decisions.

---

# 67. Testing Strategy

## 67.1 Purpose

Testing verifies that the implementation satisfies the functional, architectural, agentic, reliability, and security requirements defined by the preceding documents.

Testing must cover:

```text
Presentation Layer
Application Layer
AI Layer
Platform Layer
External Service Integration
```

The overall strategy is:

```text
                  Testing Strategy
                        │
       ┌────────────────┼────────────────┐
       ▼                ▼                ▼
   Unit Tests      Integration       System /
                     Tests          Workflow Tests
       │                │                │
       ▼                ▼                ▼
 Components       Layer Interaction   Agentic Behavior
```

---

## 67.2 Testing Levels

The implementation uses the following testing levels:

1. **Unit Testing**
2. **Integration Testing**
3. **Frontend Testing**
4. **Agent Testing**
5. **Workflow Testing**
6. **System-level validation**

The TDD explicitly identifies Pytest for backend testing and React Testing Library for frontend testing. 

---

## 67.3 Testing Principle

Each layer should be testable independently wherever practical.

```text
React Component
      ↓
FastAPI API
      ↓
Application Service
      ↓
AI / Platform Service
      ↓
Repository
      ↓
Storage
```

A failure at one layer should be isolated during testing rather than requiring the complete system for every test.

---

## 67.4 Test Pyramid

The implementation follows a test pyramid:

```text
                 System Tests
                /             \
          Workflow / Agent Tests
             /               \
       Integration Tests
          /             \
        Unit Tests
```

The largest number of tests should be low-level unit tests, with fewer expensive end-to-end tests.

---

## 67.5 Testing External AI Services

External LLM and academic APIs should not be required for every automated test.

Where practical:

```text
Production API
      │
      X
      │
Automated Test
      │
      ▼
Mock / Stub Provider
```

This keeps tests repeatable and avoids unnecessary API usage.

The source documents establish external LLM providers, academic APIs, and embedding services as external dependencies, while keeping providers configurable. 

---

## 67.6 Testing Agentic Behavior

Testing must not assume that every research request follows one fixed sequence.

The LangGraph implementation is explicitly intended to represent the **agentic control loop and workflow state**, allowing the Orchestration Agent to dynamically determine what happens next. 

Therefore tests must verify:

```text
Goal
 ↓
Plan
 ↓
Observe
 ↓
Evaluate
 ↓
Continue / Replan
 ↓
Goal Completion
```

rather than only testing a predetermined agent chain.

---

# 68. Unit Testing

## 68.1 Purpose

Unit tests verify individual modules, functions, classes, and services independently.

Backend unit testing uses **Pytest**. 

Frontend components are tested using **React Testing Library**. 

---

## 68.2 Backend Unit Tests

Backend unit tests should cover:

```text
API Schemas
Services
Repositories
Validators
Configuration
Error Handling
Agent Components
Platform Services
```

Example:

```text
tests/
└── unit/
    ├── api/
    ├── services/
    ├── repositories/
    ├── agents/
    ├── platform/
    └── utilities/
```

---

## 68.3 Service Testing

Application services should be tested independently from actual databases and external APIs.

Example:

```text
ResearchService
      │
      ├── Mock WorkflowService
      ├── Mock Context Manager
      └── Mock Agent Runtime
```

The test verifies that the service correctly coordinates its dependencies.

---

## 68.4 Repository Testing

Repository tests verify:

* Correct entity retrieval.
* Correct creation.
* Correct updates.
* Correct deletion.
* Correct filtering.
* Correct workspace scoping.

Where a real database is unnecessary, repository dependencies can be mocked.

---

## 68.5 API Schema Testing

Pydantic request and response models should be tested for:

```text
Valid Input
Invalid Input
Missing Fields
Incorrect Types
Boundary Conditions
```

For example:

```text
POST /api/v1/research

Valid Goal       → Accepted
Empty Goal       → Rejected
Missing Workspace → Rejected
Invalid UUID     → Rejected
```

---

## 68.6 Agent Unit Testing

Individual agent components should be tested without requiring the entire agentic workflow.

For example:

```text
Literature Search Agent
        │
        ▼
Mock Academic API
        │
        ▼
Search Result
        │
        ▼
Validate Output
```

This verifies the agent's own behavior independently of the Orchestrator.

---

## 68.7 Context Manager Unit Testing

The Project Context Manager should be tested for:

* Workspace filtering.
* Context retrieval.
* Memory retrieval.
* Document retrieval.
* Cache behavior.
* Invalid workspace handling.

Example:

```text
Request Workspace A
       │
       ▼
Context Manager
       │
       ▼
Only Workspace A Context
```

---

## 68.8 File Processing Unit Tests

Document-processing components should test supported input formats.

The TDD establishes document-processing components including **PyMuPDF** for PDF extraction and **python-docx** for DOCX extraction. 

Tests should cover:

```text
PDF
DOCX
TXT
Markdown
CSV
XLSX
```

where those formats are supported by the implementation.

---

## 68.9 Frontend Unit/Component Testing

React components are tested using React Testing Library.

Tests should cover:

```text
Workspace UI
Research Chat
Workflow Status
Research Results
Document Display
User Controls
Error Messages
```

Example:

```text
Research Button
      │
      ▼
User Click
      │
      ▼
API Request Mock
      │
      ▼
Loading State
      │
      ▼
Result State
```

---

## 68.10 Unit Test Isolation

Unit tests should avoid unnecessary:

* Network calls.
* Real LLM calls.
* Real academic API calls.
* Real filesystem dependencies.
* Shared production databases.

This keeps unit tests fast and deterministic.

---

# 69. Integration Testing

## 69.1 Purpose

Integration tests verify that independently implemented components communicate correctly.

The primary integration boundaries are:

```text
React ↔ FastAPI
FastAPI ↔ Services
Services ↔ PostgreSQL
Services ↔ Vector Database
AI Layer ↔ Platform Layer
Agent Runtime ↔ External Services
```

---

## 69.2 API Integration Testing

Example:

```text
React Request
     │
     ▼
FastAPI Router
     │
     ▼
Pydantic Validation
     │
     ▼
Research Service
     │
     ▼
Workflow Service
```

The test verifies that the complete request path behaves correctly.

---

## 69.3 Database Integration Testing

Database integration tests verify:

```text
Service
   │
   ▼
Repository
   │
   ▼
SQLAlchemy
   │
   ▼
PostgreSQL
```

Tests should verify:

* Entity persistence.
* Relationships.
* Transactions.
* Workspace isolation.
* Workflow state persistence.
* Checkpoint persistence.

---

## 69.4 Vector Database Integration

The semantic retrieval pipeline should be tested:

```text
Document
   │
   ▼
Parser
   │
   ▼
Chunker
   │
   ▼
Embedding
   │
   ▼
ChromaDB
   │
   ▼
Semantic Retrieval
```

The TDD identifies ChromaDB initially as the vector-store implementation. 

---

## 69.5 Workspace Integration Test

A complete workspace-indexing integration test should verify:

```text
Create Workspace
      │
      ▼
Add Research File
      │
      ▼
File Detection
      │
      ▼
Document Parsing
      │
      ▼
Chunking
      │
      ▼
Embedding
      │
      ▼
Vector Storage
      │
      ▼
Semantic Retrieval
```

This corresponds to the workspace and context architecture.

---

## 69.6 Agent–Platform Integration

Agents must obtain project information through the Project Context Manager.

Test:

```text
Agent
 │
 ▼
Context Request
 │
 ▼
Project Context Manager
 │
 ▼
Relevant Workspace Context
 │
 ▼
Agent
```

The test should ensure that an agent cannot bypass this boundary and access storage directly.

---

## 69.7 External API Integration

Academic API integrations should be tested separately.

Example:

```text
Literature Search Agent
       │
       ▼
Academic API Adapter
       │
       ▼
Mock / Test API
       │
       ▼
Normalized Research Results
```

The implementation should not make every automated test dependent on live third-party services.

---

## 69.8 Authentication Integration

The authentication path should be tested end-to-end at the backend boundary:

```text
Login
 │
 ▼
Authentication Service
 │
 ▼
Session / Token
 │
 ▼
Protected API
 │
 ▼
Authorization
```

Tests should verify both valid and invalid authentication states.

---

## 69.9 Workspace Isolation Integration Test

Example:

```text
User
 ├── Workspace A
 │      └── Paper A
 │
 └── Workspace B
        └── Paper B
```

A retrieval request for Workspace A must never return Paper B.

This verifies one of the primary architectural security boundaries.

---

# 70. Agent Testing

## 70.1 Purpose

Agent Testing verifies that individual agents behave correctly within the agentic execution architecture.

The system contains specialized research agents operating under an Orchestration Agent. The synopsis identifies capabilities such as literature retrieval, paper analysis, literature review, research-gap identification, academic writing, citation generation, publication recommendation, and reviewer simulation. 

---

## 70.2 Agent Test Layers

Agent testing should occur at three levels:

```text
Agent Testing
│
├── Agent Unit Test
├── Agent Contract Test
└── Agent Execution Test
```

---

## 70.3 Agent Unit Test

Tests the internal logic of a specialized agent.

Example:

```text
Paper Analysis Agent
       │
       ▼
Mock Paper Content
       │
       ▼
Agent
       │
       ▼
Structured Analysis
```

Expected information may include:

* Objectives.
* Methodology.
* Dataset.
* Findings.
* Limitations.
* Future work.

These outputs correspond to the research capabilities described in the project synopsis. 

---

## 70.4 Agent Contract Test

Every agent must conform to the common agent interface defined in Part 5.

Conceptually:

```text
Agent Interface
├── Input
├── Context
├── Tools
├── Execute
└── Output
```

A contract test verifies that different agents can be invoked through the same execution abstraction.

---

## 70.5 Agent Output Testing

Agent results should be tested for:

```text
Required Structure
Valid Data
Source References
Expected Fields
Error Handling
```

Output validation is especially important because downstream agents may consume previous agent results.

---

## 70.6 Agent Failure Testing

Each agent should be tested under failure conditions.

Example:

```text
Literature Search Agent
        │
        ▼
Academic API Failure
        │
        ▼
Agent Error
        │
        ▼
Execution Engine
        │
        ▼
Retry / Failure Result
```

The failure must not crash the complete application.

---

## 70.7 Orchestration Agent Testing

The Orchestration Agent requires different tests because its responsibility is decision-making rather than performing one research operation.

Tests should verify that it can:

* Interpret a research goal.
* Create a plan.
* Select suitable capabilities.
* Evaluate results.
* Continue execution.
* Request additional work.
* Replan when necessary.
* Stop when the goal is satisfied.

The architecture specifically requires adaptive execution rather than a fixed linear workflow. 

---

## 70.8 Dynamic Agent Selection Test

Example:

```text
Research Goal
     │
     ▼
Orchestrator
     │
     ├── Literature Search Agent
     ├── Paper Analysis Agent
     └── Research Gap Agent
```

The test should verify that agent selection is based on the current task/capability requirements rather than a hard-coded sequence.

---

## 70.9 Replanning Test

Example:

```text
Initial Plan
     │
     ▼
Literature Search
     │
     ▼
Evaluation
     │
     ▼
Insufficient Evidence
     │
     ▼
Replan
     │
     ▼
Additional Search
```

The test passes if the Orchestrator recognizes insufficient evidence and creates an appropriate next action.

---

## 70.10 Agent Context Testing

Agents should receive only the context required for their task.

Test:

```text
Workspace A
 ├── Paper A
 └── Paper B

Workspace B
 └── Paper C
```

An agent executing in Workspace A must not receive Paper C.

---

# 71. Workflow Testing

## 71.1 Purpose

Workflow Testing verifies the complete adaptive agentic execution model.

The workflow is not tested as a single predetermined chain.

Instead, the test verifies the control loop:

```text
Goal
 ↓
Plan
 ↓
Execute
 ↓
Observe
 ↓
Evaluate
 ↓
Continue / Replan
 ↓
Goal Completion
```

---

## 71.2 Basic Workflow Test

Example research goal:

```text
"Identify research gaps in federated learning."
```

Expected high-level behavior:

```text
Goal
 │
 ▼
Plan
 │
 ▼
Search Literature
 │
 ▼
Analyze Evidence
 │
 ▼
Evaluate
 │
 ├── Sufficient → Complete
 │
 └── Insufficient → Replan
```

The exact agent sequence must not be treated as a fixed implementation requirement.

---

## 71.3 Conditional Execution Test

Test a workflow where one task determines whether another task is required.

```text
Paper Analysis
      │
      ▼
Evaluation
      │
 ┌────┴─────┐
 ▼          ▼
Enough     Not Enough
Evidence   Evidence
 │          │
 ▼          ▼
Continue   More Search
```

This verifies adaptive decision-making.

---

## 71.4 Parallel Execution Test

Where tasks are independent:

```text
                 Plan
                  │
        ┌─────────┼─────────┐
        ▼         ▼         ▼
      Task A    Task B    Task C
        │         │         │
        └─────────┼─────────┘
                  ▼
              Evaluation
```

The workflow test verifies that independent tasks can execute concurrently where appropriate.

---

## 71.5 Replanning Workflow Test

Test:

```text
Plan v1
   │
   ▼
Execute
   │
   ▼
Observe
   │
   ▼
Evaluate
   │
   ▼
Plan v2
```

The database should preserve the relevant workflow and plan history.

---

## 71.6 Workflow Failure Test

Example:

```text
Task A ✓
Task B ✓
Task C ✗
```

Expected behavior:

```text
Completed Results
       +
Failure Information
       +
Recovery / Replanning Decision
```

Previously completed work should remain available.

---

## 71.7 Workflow Recovery Test

Test an interrupted workflow:

```text
Workflow
   │
   ▼
Checkpoint
   │
   ▼
Application Shutdown
   │
   ▼
Restart
   │
   ▼
Restore Checkpoint
   │
   ▼
Continue
```

The workflow should not unnecessarily repeat successfully persisted work.

---

## 71.8 Goal Completion Test

The final workflow test verifies that the system terminates when the goal has been sufficiently satisfied.

```text
Evaluation
   │
   ▼
Goal Satisfied?
   │
   ├── No → Continue / Replan
   │
   └── Yes
        │
        ▼
   Workflow Completed
```

This prevents indefinite agent execution.

---

# 72. Deployment

## 72.1 Deployment Model

The current architecture uses a **desktop-first client-server deployment model**.

The implementation consists of:

```text
User Machine
│
├── Tauri + React
├── Local Research Workspace
└── FastAPI / Supporting Services
       │
       ├── PostgreSQL
       ├── Vector Database
       └── External AI APIs
```

The TDD/SAD explicitly support local development and future movement to cloud infrastructure. 

---

## 72.2 Student Project Deployment

For the student implementation, a local deployment is sufficient:

```text
┌───────────────────────────────┐
│ Developer / User Machine      │
│                               │
│ Tauri Application             │
│ React Frontend                │
│ FastAPI Backend               │
│ PostgreSQL                    │
│ Vector Database               │
│ Research Workspace            │
└───────────────┬───────────────┘
                │
                ▼
         External AI APIs
```

This configuration is explicitly identified as sufficient for the student project. 

---

## 72.3 Deployment Components

The deployment consists of:

### Desktop Application

```text
Tauri
 └── React + TypeScript
```

### Backend

```text
FastAPI
 └── Python
```

### Relational Storage

```text
PostgreSQL
```

### Semantic Storage

```text
ChromaDB initially
```

### External Services

```text
LLM Providers
Academic APIs
Embedding Services
```

The technology baseline identifies these components and keeps external providers configurable. 

---

## 72.4 Startup Sequence

A local system startup can follow:

```text
Start Application
      │
      ▼
Load Configuration
      │
      ▼
Start / Verify PostgreSQL
      │
      ▼
Start Vector Database
      │
      ▼
Start FastAPI
      │
      ▼
Start Tauri Application
      │
      ▼
Connect Frontend
      │
      ▼
System Ready
```

---

## 72.5 Deployment Configuration

Configuration should be supplied through environment/configuration mechanisms rather than hard-coded secrets.

Examples include:

```text
DATABASE_URL
LLM_PROVIDER
LLM_API_KEY
ACADEMIC_API_KEY
VECTOR_DB_PATH
BACKEND_HOST
BACKEND_PORT
```

The exact variable names remain implementation choices; the important rule is that sensitive configuration is externalized.

---

# 73. Development Environment

## 73.1 Purpose

The development environment provides the tools required to build, test, and run the platform locally.

---

## 73.2 Development Stack

The TDD identifies the following implementation tools:

| Area                | Technology            |
| ------------------- | --------------------- |
| Desktop             | Tauri                 |
| Frontend            | React                 |
| Frontend Language   | TypeScript            |
| Backend             | FastAPI               |
| Backend Language    | Python                |
| AI Orchestration    | LangGraph             |
| LLM Integration     | LangChain             |
| ORM                 | SQLAlchemy            |
| Migration           | Alembic               |
| Database            | PostgreSQL            |
| Vector Store        | ChromaDB initially    |
| Embeddings          | Sentence Transformers |
| PDF Processing      | PyMuPDF               |
| DOCX Processing     | python-docx           |
| Backend Testing     | Pytest                |
| Frontend Testing    | React Testing Library |
| Python Linting      | Ruff                  |
| Python Formatting   | Black                 |
| TypeScript Linting  | ESLint                |
| Frontend Formatting | Prettier              |
| Version Control     | Git                   |



---

## 73.3 Repository Structure

The development repository mirrors the locked SAD architecture.

Conceptually:

```text
project/
│
├── desktop/
│   └── src/
│
├── backend/
│   ├── api/
│   ├── services/
│   ├── agents/
│   ├── platform/
│   ├── repositories/
│   ├── models/
│   └── tests/
│
├── migrations/
│
├── tests/
│
├── docs/
│
└── README
```

The exact final directory structure follows the implementation structure defined earlier in the TDD.

---

## 73.4 Development Services

A developer environment should provide:

```text
Tauri
React Development Server
FastAPI Development Server
PostgreSQL
ChromaDB
External API Access
```

---

## 73.5 Local Research Workspace

The developer can maintain a local test workspace:

```text
research-workspace/
│
├── papers/
├── notes/
├── datasets/
├── drafts/
└── outputs/
```

This allows workspace indexing and context retrieval to be tested using realistic project resources.

---

## 73.6 Development Workflow

A typical implementation cycle is:

```text
Code
 │
 ▼
Lint
 │
 ▼
Unit Tests
 │
 ▼
Integration Tests
 │
 ▼
Agent Tests
 │
 ▼
Workflow Tests
 │
 ▼
Manual Validation
```

The exact CI/CD automation is not fixed by the current source documents, so it should not be treated as an architectural requirement.

---

# 74. Production/Future Deployment

## 74.1 Purpose

The architecture is intended to support future cloud deployment without changing the five-layer logical architecture.

The SAD explicitly identifies future cloud deployment as a scalability/future capability. 

The project synopsis also lists cloud deployment as future scope. 

---

## 74.2 Future Cloud Architecture

The logical structure can become:

```text
                 Tauri Desktop
                      │
                      ▼
                  Cloud API
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
       AI Layer   Platform     Database
                      │
                      ▼
               External Services
```

The logical five-layer architecture remains unchanged.

---

## 74.3 Cloud Migration Principle

The cloud deployment should be a **deployment change**, not an architectural redesign.

The following logical responsibilities remain:

```text
Presentation
Application
AI
Platform
External Services
```

Only their physical deployment locations may change.

---

## 74.4 Future Production Components

A future deployment may separate:

```text
Desktop Client
      │
      ▼
API Service
      │
      ├── Workflow / AI Runtime
      │
      ├── Platform Services
      │
      ├── PostgreSQL
      │
      ├── Vector Storage
      │
      └── External AI / Academic APIs
```

The source documents do not specify a particular cloud vendor, container orchestrator, managed database provider, or production hosting platform. Therefore, those choices remain outside the current fixed TDD architecture.

---

## 74.5 Future Scalability

The architecture is intended to support:

* Additional AI agents.
* Additional academic APIs.
* Alternative LLM providers.
* Additional document formats.
* Cloud deployment.

The SAD explicitly identifies these as scalability/extensibility goals. 

---

## 74.6 Future Mobile Support

Mobile deployment is a future enhancement rather than a Version 1 implementation requirement.

The project synopsis lists mobile support under future scope together with cloud deployment. 

Therefore:

```text
Version 1
    │
    └── Desktop-first

Future
    │
    ├── Cloud
    └── Mobile
```

No mobile-specific architecture is introduced into the current TDD.

---

# Part 12 — Complete Testing & Deployment Flow

The implementation lifecycle is:

```text
                 Development
                     │
                     ▼
                  Coding
                     │
                     ▼
             Unit Testing
                     │
                     ▼
          Integration Testing
                     │
                     ▼
              Agent Testing
                     │
                     ▼
            Workflow Testing
                     │
                     ▼
             System Validation
                     │
                     ▼
                Deployment
                     │
             ┌───────┴────────┐
             ▼                ▼
        Student / Local   Future Cloud
         Deployment       Deployment
```

The critical point is that **testing validates the same adaptive architecture that will be deployed**. The system must not pass tests merely because a predetermined linear agent sequence works; the agentic control loop, dynamic planning, evaluation, replanning, and recovery behavior must also be testable. The TDD explicitly requires LangGraph to represent the agentic control loop rather than a fixed linear workflow. 

---

# Part 12 — Technical Summary

The implementation rules established by Part 12 are:

1. **Testing covers the Presentation, Application, AI, Platform, and External Service boundaries.**
2. **Pytest is the backend testing framework.**
3. **React Testing Library is used for frontend testing.**
4. **Unit tests validate individual modules and services.**
5. **Integration tests validate communication between architectural components.**
6. **Agent tests validate specialized agents independently and through the common agent interface.**
7. **Workflow tests validate the complete adaptive agentic execution model.**
8. **Testing must cover dynamic planning, evaluation, replanning, conditional execution, and parallel execution where applicable.**
9. **The test architecture must not assume a permanently fixed agent sequence.**
10. **External LLM and academic APIs should be isolated from ordinary automated tests where practical.**
11. **Workspace isolation must be tested explicitly.**
12. **Project Context Manager boundaries must be tested to ensure agents do not bypass controlled context access.**
13. **Workflow failure and recovery must be tested.**
14. **Checkpoint-based workflow recovery must be tested.**
15. **The student implementation can be deployed locally.**
16. **The local deployment consists of Tauri/React, FastAPI, PostgreSQL, vector storage, the local research workspace, and external AI APIs.**
17. **The development toolchain includes LangGraph, LangChain, SQLAlchemy, Alembic, PyMuPDF, python-docx, Pytest, React Testing Library, Ruff, Black, ESLint, Prettier, and Git.** 
18. **Production cloud deployment is a future deployment option, not a new architecture.**
19. **No specific cloud provider or production orchestration platform is fixed by the current documents.**
20. **The five-layer architecture remains unchanged between local and future cloud deployment.**

The deployment direction is therefore consistent with the SAD: **desktop-first for Version 1, local/controlled deployment for the student implementation, with cloud deployment preserved as a future evolution without changing the logical architecture.** 

**Part 12 — Testing & Deployment is complete.**

--- 

# Part 13 — Final Technical Traceability

Part 13 closes the TDD by connecting the complete documentation chain:

```text
PRD
 │
 ▼
FSD
 │
 ▼
AAS
 │
 ▼
SAD
 │
 ▼
TDD
 │
 ▼
Implementation
```

The TDD is specifically intended to translate the SAD into implementation-level modules, classes, interfaces, APIs, data models, agent execution mechanisms, workflow state, storage, error handling, testing, and deployment configuration. 

---

# 75. PRD → FSD → AAS → SAD → TDD Traceability

## 75.1 Purpose

Traceability ensures that every major product requirement has a corresponding functional specification, agent specification where applicable, architectural component, and technical implementation.

The existing architecture documents already establish a requirement-to-architecture traceability matrix. 

The final TDD extends that chain to implementation.

---

## 75.2 Documentation Hierarchy

| Document | Primary Responsibility                               |
| -------- | ---------------------------------------------------- |
| **PRD**  | What the product must achieve                        |
| **FSD**  | What the system must functionally do                 |
| **AAS**  | What AI agents do and how they behave                |
| **SAD**  | How the complete system is architecturally organized |
| **TDD**  | How the architecture is technically implemented      |

Therefore:

```text
PRD
"What is required?"
       ↓
FSD
"What functions provide it?"
       ↓
AAS
"What agents provide AI capabilities?"
       ↓
SAD
"Where do those capabilities belong?"
       ↓
TDD
"How are they implemented?"
```

---

## 75.3 Core Functional Traceability

The existing architecture traceability identifies the relationship between PRD requirements, FSD modules, AAS agents, and SAD components. 

The final implementation mapping is:

| Requirement                     | PRD   | FSD                       | AAS                     | SAD                           | TDD                                              |
| ------------------------------- | ----- | ------------------------- | ----------------------- | ----------------------------- | ------------------------------------------------ |
| Research Workspace              | FR-01 | Workspace Management      | Context Access          | Workspace Services            | Workspace APIs + Workspace Services + PostgreSQL |
| Resource Import                 | FR-02 | Workspace Import          | Context Access          | Workspace Services            | File APIs + File Monitoring                      |
| File Indexing                   | FR-03 | Indexing                  | Context Retrieval       | Indexing Architecture         | Parsing + Chunking + Embeddings + Vector Store   |
| Literature Search               | FR-04 | Literature Search         | Literature Search Agent | Knowledge Layer               | Agent + Academic API Adapter                     |
| Paper Analysis                  | FR-05 | Paper Analysis            | Paper Analysis Agent    | Knowledge Layer               | Agent + Context Manager + LLM                    |
| Literature Review               | FR-06 | Literature Review         | Literature Review Agent | Knowledge Layer               | Agent + Retrieval + LLM                          |
| Research Gaps                   | FR-07 | Gap Identification        | Research Gap Agent      | Knowledge Layer               | Agent + Evaluation + Context                     |
| Research Outline                | FR-08 | Outline Generation        | Outline Agent           | Writing Layer                 | Agent + Workflow Runtime                         |
| Academic Writing                | FR-09 | Writing Assistance        | Writing Agent           | Writing Layer                 | Agent + Context + LLM                            |
| Citation                        | FR-10 | Citation Management       | Citation Agent          | Writing Layer                 | Agent + Citation Processing                      |
| Conference Recommendation       | FR-11 | Conference Recommendation | Conference Agent        | Publication Layer             | Agent + Academic Data                            |
| Journal Recommendation          | FR-12 | Journal Recommendation    | Journal Agent           | Publication Layer             | Agent + Academic Data                            |
| Reviewer Simulation             | FR-13 | Reviewer Simulation       | Reviewer Agent          | Publication Layer             | Agent + Evaluation                               |
| Goal Understanding              | FR-14 | AI Orchestration          | Orchestration Agent     | Agentic Control Loop          | Orchestration Agent + LangGraph                  |
| Dynamic Agent Selection         | FR-15 | AI Orchestration          | Orchestration Agent     | Agentic Control Loop          | Agent Registry + Agent Selection                 |
| Intermediate Evaluation         | FR-16 | AI Orchestration          | Orchestration Agent     | Evaluation                    | Evaluation Service                               |
| Dynamic Replanning              | FR-17 | Adaptive Workflow         | Orchestration Agent     | Workflow State + Orchestrator | Plan Versioning + Replanning                     |
| Goal Completion                 | FR-18 | Adaptive Workflow         | Orchestration Agent     | Agentic Control Loop          | Goal Evaluation                                  |
| Repeat / Skip / Introduce Tasks | FR-19 | Adaptive Workflow         | Orchestration Agent     | Agentic Execution             | Task Runtime + Replanning                        |
| User Intervention               | FR-20 | Adaptive Workflow         | Orchestration Agent     | User Interaction              | Workflow Pause/Resume APIs                       |

The FSD explicitly defines FR-14 through FR-20 as the additional autonomous-agentic requirements. 

---

## 75.4 Agent Traceability

The research capabilities originate from the project synopsis and are implemented as specialized agents under an orchestration agent. 

```text
                         AI LAYER
                            │
                            ▼
                 ┌─────────────────────┐
                 │ ORCHESTRATION AGENT │
                 └──────────┬──────────┘
                            │
                 Dynamic Selection
                            │
       ┌────────┬───────────┼───────────┬────────┐
       ▼        ▼           ▼           ▼        ▼
 Literature   Paper      Literature    Gap    Outline
  Search     Analysis      Review     Agent    Agent
       │        │           │           │        │
       └────────┴───────────┴───────────┴────────┘
                            │
                            ▼
                    Writing / Citation
                            │
                            ▼
                    Publication Agents
                            │
                            ▼
                    Reviewer Agent
```

The important implementation rule is that the Orchestration Agent remains responsible for workflow decisions while specialized agents perform individual research capabilities. 

---

## 75.5 Agentic Traceability

The updated architecture introduces a critical distinction from a purely linear workflow.

### Earlier conceptual flow

```text
Search
 ↓
Analyze
 ↓
Review
 ↓
Gap
 ↓
Outline
```

### Final agentic implementation

```text
Goal
 ↓
Plan
 ↓
Select
 ↓
Execute
 ↓
Observe
 ↓
Evaluate
 ↓
┌───────────────┬───────────────┐
│               │               │
▼               ▼               ▼
Continue       Replan        Finish
```

This goal-driven execution model is explicitly required by the TDD. 

---

# 76. Architecture Compliance

## 76.1 Five-Layer Architecture

The SAD establishes the **Five-Layer architecture as frozen** for Version 2.0.

No additional architectural layer is introduced. 

```text
┌───────────────────────────────┐
│ 1. Presentation Layer         │
├───────────────────────────────┤
│ 2. Application Layer          │
├───────────────────────────────┤
│ 3. AI Layer                   │
├───────────────────────────────┤
│ 4. Platform Layer             │
├───────────────────────────────┤
│ 5. External Services Layer    │
└───────────────────────────────┘
```

The TDD complies with this structure.

---

## 76.2 Presentation Layer Compliance

Implementation:

```text
Tauri
 +
React
 +
TypeScript
```

Responsibilities include:

* Workspace interaction.
* Research interaction.
* AI chat.
* Workflow monitoring.
* Research artifact display.
* User controls.

These responsibilities are part of the TDD scope. 

### Compliance

**Status: ✅ Compliant**

---

## 76.3 Application Layer Compliance

Implementation:

```text
FastAPI
 +
Python
```

Responsibilities:

* REST APIs.
* Authentication.
* Request validation.
* Application services.
* Workflow management.
* Frontend/AI/Platform communication.



### Compliance

**Status: ✅ Compliant**

---

## 76.4 AI Layer Compliance

Implementation includes:

* Orchestration Agent.
* Specialized agents.
* Agent Registry.
* Agent Execution Engine.
* Dynamic planning.
* Dynamic agent selection.
* Evaluation.
* Replanning.
* Iterative execution.
* Conditional execution.
* Parallel execution where appropriate.



### Compliance

**Status: ✅ Compliant**

---

## 76.5 Platform Layer Compliance

Implementation includes:

* Project Context Manager.
* Workspace Services.
* Knowledge Services.
* Memory Services.
* Workflow State Services.
* Storage Services.
* Background processing.



### Compliance

**Status: ✅ Compliant**

---

## 76.6 External Services Compliance

The architecture keeps external dependencies outside the internal five-layer implementation boundary.

External services include:

* LLM providers.
* Academic literature APIs.
* Embedding services.

The exact providers remain configurable. 

### Compliance

**Status: ✅ Compliant**

---

## 76.7 Agent Boundary Compliance

The TDD requires:

```text
Agent
 ↓
Project Context Manager
 ↓
Platform Services
 ↓
Authorized Data
```

Agents do **not** directly access the filesystem or databases. 

### Compliance

**Status: ✅ Compliant**

---

## 76.8 Persistent Workflow Compliance

Workflow state is persisted to support:

* Resume.
* Failure recovery.
* Agent execution tracking.
* Replanning.
* Execution history.



### Compliance

**Status: ✅ Compliant**

---

## 76.9 Human Oversight Compliance

The system can autonomously perform research tasks, but the researcher remains responsible for final academic decisions and generated content. 

### Compliance

**Status: ✅ Compliant**

---

# 77. Technical Decisions

This section records the major implementation decisions made during the TDD.

## 77.1 Desktop Framework

**Decision:** Tauri

**Purpose:** Desktop runtime for the React application.

```text
Tauri
 └── React + TypeScript
```

The TDD technology stack identifies Tauri as the desktop runtime. 

**Status: Locked**

---

## 77.2 Frontend Framework

**Decision:** React + TypeScript

**Purpose:** Component-based desktop user interface.

**Status: Locked**

---

## 77.3 Backend Framework

**Decision:** FastAPI + Python 3.12+

**Purpose:**

* REST APIs.
* Application services.
* Authentication.
* Workflow management.
* Backend coordination.



**Status: Locked**

---

## 77.4 Agent Orchestration Framework

**Decision:** LangGraph

**Purpose:**

* Agent execution.
* Workflow state.
* Adaptive control loop.
* Dynamic planning.
* Replanning.

The TDD specifically identifies LangGraph as the agent execution/state-graph technology. 

**Status: Locked**

---

## 77.5 LLM Integration

**Decision:** LangChain abstraction + configurable LLM provider.

The architecture deliberately avoids coupling the AI layer to one provider. The underlying architecture defines an LLM interface that can support different providers. 

**Status: Locked at abstraction level; provider remains configurable**

---

## 77.6 Academic Search Integration

The architecture uses an abstraction around academic search providers.

Supported sources identified by the project include:

* Semantic Scholar.
* CrossRef.
* arXiv.
* OpenAlex.



The agent should avoid embedding provider-specific logic directly inside the Literature Search Agent.

**Status: Interface locked; provider combination remains configurable**

---

## 77.7 Relational Database

**Decision:** PostgreSQL

**Purpose:**

* Metadata.
* Workflow state.
* Agent execution records.
* Memory.
* Conversations.
* Structured application data.

**Status: Locked**

---

## 77.8 ORM

**Decision:** SQLAlchemy

**Purpose:** PostgreSQL access and relational entity management.

**Status: Locked**

---

## 77.9 Database Migration

**Decision:** Alembic

**Purpose:** Schema versioning and database migrations.

**Status: Locked**

---

## 77.10 Vector Database

**Decision:** ChromaDB initially.

The current TDD establishes ChromaDB as the initial vector-store implementation. The earlier architecture allows the vector-store implementation to remain abstracted. 

The original synopsis mentions FAISS, while the updated TDD selects ChromaDB initially. 

**Status: ChromaDB — current implementation choice**

---

## 77.11 Embeddings

**Decision:** Sentence Transformers

**Purpose:** Embedding generation for semantic retrieval.



**Status: Locked for initial implementation**

---

## 77.12 Document Processing

**Decision:**

* PyMuPDF for PDF processing.
* python-docx for DOCX processing.



**Status: Locked for initial implementation**

---

## 77.13 API Style

**Decision:** RESTful APIs using JSON.

The TDD development standards explicitly define RESTful APIs and JSON as the communication format. 

**Status: Locked**

---

## 77.14 Architecture Style

**Decision:** Layered Multi-Agent Architecture.

The five-layer architecture is frozen and the Version 2.0 update adds adaptive agentic execution capabilities without introducing another architecture. 

**Status: Locked**

---

## 77.15 Agent Execution Model

**Decision:** Goal-driven adaptive execution.

The implementation must support:

```text
Goal
 ↓
Plan
 ↓
Select
 ↓
Execute
 ↓
Observe
 ↓
Evaluate
 ↓
Continue / Replan / Finish
```



**Status: Locked**

---

## 77.16 Human Control

**Decision:** Controlled autonomy.

The system may autonomously perform research tasks, but the researcher retains responsibility for final academic decisions and generated content. 

**Status: Locked**

---

# 78. Final TDD Checklist

This checklist represents the **technical completion criteria for the TDD**, not implementation completion. A checked item means the technical design has been defined; it does **not** mean the software has already been implemented.

---

## 78.1 Foundation & Architecture

* [x] TDD purpose defined.
* [x] TDD scope defined.
* [x] TDD design principles defined.
* [x] Five-layer architecture preserved.
* [x] Architecture-to-code mapping defined.
* [x] Technology stack defined.
* [x] Development standards defined.

---

## 78.2 Desktop & Frontend

* [x] Tauri architecture defined.
* [x] React application structure defined.
* [x] Workspace UI defined.
* [x] Frontend state management defined.
* [x] Frontend/backend communication defined.

---

## 78.3 Backend

* [x] FastAPI architecture defined.
* [x] API layer defined.
* [x] Service layer defined.
* [x] Repository layer defined.
* [x] Dependency injection defined.
* [x] Configuration defined.
* [x] Error handling defined.

---

## 78.4 Agentic AI

* [x] AI Layer defined.
* [x] Orchestration Agent defined.
* [x] Agent Registry defined.
* [x] Agent Execution Engine defined.
* [x] Dynamic planning defined.
* [x] Dynamic agent selection defined.
* [x] Evaluation defined.
* [x] Replanning defined.

---

## 78.5 Agent Execution

* [x] Agent interface defined.
* [x] Agent state defined.
* [x] Context injection defined.
* [x] Tool access defined.
* [x] Output validation defined.
* [x] Agent communication protocol defined.
* [x] Agent failure handling defined.

---

## 78.6 Adaptive Workflow

* [x] Execution loop defined.
* [x] Observation defined.
* [x] Evaluation defined.
* [x] Replanning defined.
* [x] Iteration defined.
* [x] Conditional execution defined.
* [x] Parallel execution defined.
* [x] Goal completion defined.
* [x] Controlled autonomy defined.
* [x] User intervention defined.

The FSD explicitly requires the system to interpret high-level goals, generate plans, dynamically select agents, evaluate results, replan, repeat/skip/introduce tasks, determine goal completion, and request user intervention when required. 

---

## 78.7 Project Context & Workspace

* [x] Project Context Manager defined.
* [x] Workspace management defined.
* [x] File monitoring defined.
* [x] Document parsing defined.
* [x] Chunking defined.
* [x] Embedding generation defined.
* [x] Semantic retrieval defined.
* [x] Incremental indexing defined.
* [x] Workspace isolation defined.

---

## 78.8 Memory & Knowledge

* [x] Project Memory defined.
* [x] Conversation Memory defined.
* [x] Context Cache defined.
* [x] Knowledge Storage defined.
* [x] Memory lifecycle defined.
* [x] Workspace-scoped memory defined.

---

## 78.9 Database & Data Models

* [x] PostgreSQL architecture defined.
* [x] Vector database architecture defined.
* [x] Entity models defined.
* [x] Workflow models defined.
* [x] Agent execution models defined.
* [x] Workflow checkpoint persistence defined.
* [x] Database migration strategy defined.

---

## 78.10 API Specification

* [x] API design principles defined.
* [x] Workspace APIs defined.
* [x] Research APIs defined.
* [x] Workflow APIs defined.
* [x] Agent execution APIs defined.
* [x] Authentication boundary defined.
* [x] Authorization boundary defined.
* [x] Asynchronous workflow execution defined.
* [x] Workflow event mechanism defined.

---

## 78.11 Security & Reliability

* [x] Authentication defined.
* [x] Authorization defined.
* [x] Workspace isolation defined.
* [x] API security defined.
* [x] Failure recovery defined.
* [x] Data protection defined.
* [x] Agent failure recovery defined.
* [x] External-service failure handling defined.
* [x] Partial-result handling defined.
* [x] Workflow recovery defined.

---

## 78.12 Testing & Deployment

* [x] Testing strategy defined.
* [x] Unit testing defined.
* [x] Integration testing defined.
* [x] Agent testing defined.
* [x] Workflow testing defined.
* [x] Local deployment defined.
* [x] Development environment defined.
* [x] Future production/cloud direction defined.

---

## 78.13 Final Traceability

* [x] PRD → FSD traceability defined.
* [x] FSD → AAS traceability defined.
* [x] AAS → SAD traceability defined.
* [x] SAD → TDD implementation mapping defined.
* [x] Functional requirements mapped to technical implementation.
* [x] Agent capabilities mapped to technical implementation.
* [x] Adaptive agentic requirements mapped to technical implementation.
* [x] Architecture compliance verified.
* [x] Major technical decisions recorded.

---

# Final TDD Status

With Part 13 completed, the TDD structure is now complete:

```text
Part 1   Foundation & Technical Standards       ✅
Part 2   Desktop & Frontend                     ✅
Part 3   Backend                                ✅
Part 4   Agentic AI                             ✅
Part 5   Agent Execution & Communication        ✅
Part 6   Adaptive Agentic Workflow              ✅
Part 7   Project Context & Workspace            ✅
Part 8   Memory & Knowledge                     ✅
Part 9   Database & Data Models                 ✅
Part 10  API Specification                      ✅
Part 11  Security & Reliability                 ✅
Part 12  Testing & Deployment                   ✅
Part 13  Final Technical Traceability           ✅
```

### Documentation chain

```text
PRD v1.1
   │
   ▼
FSD
   │
   ▼
AAS
   │
   ▼
SAD v2.0
   │
   ▼
TDD v2.0
   │
   ▼
Implementation
```

The key architectural conclusion is that the updated TDD **does not turn the system into another architecture**. It implements the frozen five-layer architecture while making the AI execution model genuinely goal-driven and adaptive: the system can plan, select agents dynamically, observe results, evaluate progress, replan, repeat or introduce tasks, and terminate when the research goal is sufficiently satisfied.  

**Part 13 — Final Technical Traceability is complete.**

### TDD v2.0 — Overall Status: **COMPLETE AS A TECHNICAL DESIGN DOCUMENT** ✅

This means the **documentation/design is complete**. It does **not** mean all implementation checklist items have been coded yet; those become the development and testing work that follows.
