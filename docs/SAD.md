## Agentic AI Research Assistant

### A Multi-Agent Platform for Intelligent Research Writing and Publication Support

| Document Information   | Details                                                                                                        |
| ---------------------- | -------------------------------------------------------------------------------------------------------------- |
| **Project Name**       | Agentic AI Research Assistant: A Multi-Agent Platform for Intelligent Research Writing and Publication Support |
| **Document Type**      | System Architecture Document (SAD)                                                                             |
| **Version**            | **2.0**                                                                                                        |
| **Status**             | Draft                                                                                                          |
| **Prepared By**        | Team E-05                                                                                                      |
| **Architecture Style** | Layered Multi-Agent Enterprise Architecture                                                                    |
| **Deployment Model**   | Desktop-First Client–Server Architecture                                                                       |
| **Technology Stack**   | Tauri, React, FastAPI, PostgreSQL, Vector Database, LLM APIs                                                   |
| **AI Execution Model** | Goal-Driven Adaptive Multi-Agent Architecture                                                                  |

> **Architecture Baseline:** The Five-Layer architecture remains frozen. Version 2.0 does not introduce another architectural style or additional architectural layer. It extends the existing architecture with adaptive agentic execution capabilities.

---

# Table of Contents

1. Document Purpose
2. Scope
3. Architectural Goals
4. Architecture Principles
5. System Context
6. Architectural Drivers
7. Quality Attributes
8. Architecture Constraints
9. Five-Layer System Architecture
10. Layer Communication Rules
11. High-Level Component Architecture
12. Component Responsibilities
13. Architectural Boundaries
14. Architectural Benefits
15. Platform Layer Architecture
16. Workspace Indexing Architecture
17. Context Retrieval Architecture
18. AI Layer Architecture
19. Agentic Execution Architecture
20. Agent Execution State
21. Dynamic Planning and Replanning
22. Data Flow Architecture
23. Sequence Diagrams
24. Deployment Architecture
25. Technology Stack
26. Security Architecture
27. Scalability Strategy
28. Fault Tolerance
29. Logging & Monitoring
30. Architectural Design Decisions
31. Future Architecture Roadmap
32. Architecture Compliance Checklist
33. Architecture Summary

---

# 1. Document Purpose

The **System Architecture Document (SAD)** defines the high-level technical architecture of the Agentic AI Research Assistant.

It describes:

* How the software system is organized.
* How the five architectural layers interact.
* How AI agents communicate.
* How project context is managed.
* How research information flows through the system.
* How autonomous agent execution is controlled.
* How workflow state is maintained.
* How the system evaluates intermediate results.
* How the system dynamically adapts its execution plan.

The SAD serves as the primary architectural reference for:

* Software implementation
* Integration
* Testing
* Deployment
* Maintenance
* Future extension

The SAD does **not** define low-level implementation details such as class structures, database schemas, API payload definitions, or detailed algorithms. Those remain part of the **Technical Design Document (TDD)**.

---

# 2. Scope

This document covers the architecture of the complete system.

The architecture consists of five fixed layers:

```text
┌─────────────────────────────────────┐
│       1. Presentation Layer         │
├─────────────────────────────────────┤
│        2. Application Layer         │
├─────────────────────────────────────┤
│             3. AI Layer             │
├─────────────────────────────────────┤
│          4. Platform Layer          │
├─────────────────────────────────────┤
│        5. External Services         │
└─────────────────────────────────────┘
```

The document defines:

* Architectural components
* Layer responsibilities
* Component interactions
* AI agent architecture
* Agent orchestration
* Context management
* Memory architecture
* Workflow state
* Dynamic planning
* Replanning
* Data flow
* Deployment architecture
* Security
* Scalability
* Fault tolerance
* Observability

---

# 3. Architectural Goals

The architecture maintains all previously defined goals while adding explicit support for adaptive agentic execution.

---

## 3.1 Modularity

The system shall consist of independent modules with clearly defined responsibilities.

Each AI agent shall perform a specialized task.

---

## 3.2 Scalability

The architecture shall support the addition of:

* New AI agents
* New academic APIs
* New document formats
* Alternative LLM providers
* Future cloud deployment

without requiring a redesign of the five-layer architecture.

---

## 3.3 Maintainability

Components shall remain loosely coupled and highly cohesive.

Each layer shall have clearly defined responsibilities.

---

## 3.4 Extensibility

The architecture shall support future:

* AI agents
* Platform services
* External integrations
* Research domains
* LLM providers

without changing the fundamental architecture.

---

# 3.5 Goal-Driven Execution

The system shall execute workflows based on the **research goal**, rather than requiring every research task to follow a predefined sequence.

For example, the system should be capable of deciding:

```text
Research Goal
      ↓
Literature Search
      ↓
Paper Analysis
      ↓
Research Gap
      ↓
Evaluation
      ↓
Gap Evidence Insufficient
      ↓
Additional Literature Search
```

The second literature search is generated because the system determined that additional evidence was necessary.

---

# 3.6 Adaptive Planning

The initial workflow plan shall not be considered immutable.

The Orchestration Agent shall be capable of modifying the plan based on intermediate results.

```text
Initial Plan
     ↓
Execute
     ↓
Observe
     ↓
Evaluate
     ↓
Modify Plan
     ↓
Execute New Plan
```

---

# 3.7 Controlled Autonomy

The system shall be autonomous within defined boundaries.

The Orchestration Agent may:

* Select agents.
* Repeat agents.
* Skip unnecessary tasks.
* Add tasks.
* Execute independent tasks in parallel.
* Replan workflows.
* Determine when the research goal has been sufficiently satisfied.

However, the system shall remain subject to:

* Resource limits
* Execution limits
* User cancellation
* Workspace permissions
* Defined system constraints

---

# 3.8 Reliability

Failure of an individual agent or external service shall not automatically terminate the entire research workflow.

The system should attempt:

* Retry
* Alternative execution
* Partial completion
* Replanning
* User intervention

where appropriate.

---

# 3.9 Performance

The architecture shall minimize:

* Unnecessary LLM requests
* Duplicate searches
* Repeated document processing
* Redundant embeddings
* Unnecessary context retrieval
* Repeated API calls

Agentic behavior must therefore be **controlled**, rather than continuously invoking agents without evaluating whether further execution is necessary.

---

# 3.10 Security

Research data shall remain isolated within individual workspaces.

AI agents shall only receive context that they are authorized and required to access.

The system shall not modify project files without explicit authorization.

---

# 4. Architecture Principles

The existing architecture principles remain valid.

The following principles are additionally emphasized for the agentic execution model.

---

# 4.1 Layered Architecture

The system follows the fixed five-layer architecture:

```text
Presentation
     ↓
Application
     ↓
AI
     ↓
Platform
     ↓
External Services
```

No additional architectural layer is introduced.

---

# 4.2 Single Responsibility

Every architectural component shall have one primary responsibility.

For example:

* Orchestration Agent → workflow coordination
* Literature Search Agent → literature retrieval
* Paper Analysis Agent → paper analysis
* Project Context Manager → context management
* File Parser → document extraction

---

# 4.3 Separation of Intelligence and Infrastructure

AI agents are responsible for reasoning.

Platform services are responsible for:

* Files
* Indexing
* Retrieval
* Memory
* Storage
* Context construction

This separation remains unchanged.

---

# 4.4 Centralized Context Management

The **Project Context Manager** remains the central gateway for project context.

AI agents shall not directly access:

* Filesystem
* PostgreSQL
* Vector Database
* Persistent memory stores

unless explicitly mediated through Platform Layer services.

---

# 4.5 Centralized Workflow Orchestration

The **Orchestration Agent** is the only component responsible for workflow-level decision-making.

Specialized agents may provide:

* Results
* Evidence
* Confidence
* Recommendations
* Missing information

but they cannot independently control the overall workflow.

---

# 4.6 Stateless Specialized Agents

Specialized AI agents do not maintain persistent workflow state internally.

Persistent state is managed by the Platform Layer.

This allows agents to be:

* Reused
* Replaced
* Retried
* Tested independently
* Scaled independently

---

# 4.7 Context Isolation

Agents receive only the context relevant to their current task.

For example:

```text
Citation Agent
      ↓
Citation Context

NOT:

Entire Workspace
```

This reduces context pollution and unnecessary token usage.

---

# 4.8 Observe–Evaluate–Act

The agentic system follows:

```text
Act
 ↓
Observe
 ↓
Evaluate
 ↓
Act Again / Replan / Finish
```

This is a critical architectural principle for making the workflow genuinely adaptive rather than simply a fixed chain of AI calls.

---

# 4.9 Goal Over Workflow

The system does not treat a predefined sequence as the objective.

Instead:

> **The research goal is the objective; the workflow is the means of achieving it.**

Therefore, the system may use different execution paths to achieve the same research goal.

---

# 4.10 Human Control

The researcher remains the final authority over:

* Research direction
* Generated content
* Important research decisions
* Final manuscript
* Publication decisions

The system assists and automates research tasks but does not replace researcher responsibility.

---

# 5. System Context

The Agentic AI Research Assistant operates as a **desktop-first research environment** that combines local project resources, AI reasoning, academic knowledge sources, and persistent project context.

The system interacts with four primary external entities:

---

## 5.1 Researcher

The researcher interacts with the desktop application to:

* Create research workspaces
* Import resources
* Search literature
* Analyze papers
* Generate research artifacts
* Improve writing
* Review research
* Receive publication recommendations

---

## 5.2 Local Workspace

The user's selected project folder contains:

* Research papers
* Notes
* Source code
* Datasets
* Documents
* Generated research artifacts

The desktop application can access this workspace according to user permissions.

This is one of the primary reasons for choosing the **Tauri desktop architecture**.

---

## 5.3 External AI Services

The system communicates with:

* OpenAI
* Anthropic
* Google Gemini
* Local LLMs in future versions

through a controlled LLM interface.

---

## 5.4 Academic Knowledge Sources

The system may communicate with:

* Semantic Scholar
* CrossRef
* arXiv
* OpenAlex

to retrieve academic information.

---

# 5.5 Updated System Context

```text
                    ┌──────────────────────────┐
                    │        Researcher        │
                    └────────────┬─────────────┘
                                 │
                                 ▼
              ┌────────────────────────────────────┐
              │ Agentic AI Research Assistant      │
              │                                    │
              │       Tauri Desktop Application   │
              └───────────────┬────────────────────┘
                              │
          ┌───────────────────┼─────────────────────┐
          │                   │                     │
          ▼                   ▼                     ▼
┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐
│ Local Workspace │   │ Academic APIs   │   │  LLM Providers  │
│                 │   │                 │   │                 │
│ PDFs            │   │ Semantic        │   │ OpenAI          │
│ DOCX            │   │ Scholar         │   │ Anthropic       │
│ Code            │   │ CrossRef        │   │ Gemini          │
│ Notes           │   │ arXiv           │   │ Local LLM*      │
│ Datasets        │   │ OpenAlex        │   │                 │
└─────────────────┘   └─────────────────┘   └─────────────────┘
```

---

# 6. Architectural Drivers

The architecture is driven by the following requirements.

| Driver                   | Architectural Impact                 |
| ------------------------ | ------------------------------------ |
| Multi-Agent AI           | Layered AI architecture              |
| Goal-Driven Execution    | Centralized Orchestration Agent      |
| Dynamic Replanning       | Persistent workflow state            |
| Large Research Projects  | Workspace-centric architecture       |
| Long-Term Context        | Project Context Manager              |
| Large Documents          | Parsing, indexing and retrieval      |
| Multiple AI Agents       | Standardized agent interfaces        |
| Desktop Workspace Access | Tauri                                |
| Research Privacy         | Local workspace isolation            |
| Extensibility            | Modular service boundaries           |
| Future Cloud Support     | Separated UI, AI and Platform layers |

---

# 6.1 New Agentic Architectural Drivers

The following drivers are specifically introduced by the updated agentic model.

### Intermediate Evaluation

The system must evaluate whether an agent's output sufficiently advances the research goal.

---

### Dynamic Replanning

The system must be capable of changing the workflow after observing intermediate results.

---

### Workflow State

The system must persist the state of an ongoing research workflow.

---

### Iterative Execution

An agent may be executed multiple times when additional work is required.

---

### Conditional Execution

An agent may be skipped or invoked based on the current state of the research.

---

### Parallel Execution

Independent tasks may execute simultaneously.

---

### Goal Completion

The system must have a mechanism for determining whether the research objective has been sufficiently addressed.

---

# 7. Quality Attributes

The existing quality attributes remain unchanged, with additional emphasis on agentic behavior.

| Attribute           | Description                                       |
| ------------------- | ------------------------------------------------- |
| **Modularity**      | Independent architectural components              |
| **Scalability**     | Easy addition of agents and services              |
| **Maintainability** | Clear separation of responsibilities              |
| **Performance**     | Optimized context retrieval and execution         |
| **Reliability**     | Graceful handling of failures                     |
| **Security**        | Workspace isolation                               |
| **Extensibility**   | Future agents and integrations                    |
| **Observability**   | Centralized workflow monitoring                   |
| **Adaptability**    | Workflow can change based on intermediate results |
| **Recoverability**  | Workflow state can be restored after interruption |

---

# 8. Architecture Constraints

The following constraints remain fixed.

* The system uses a **desktop-first deployment model**.
* Tauri remains the desktop framework.
* The architecture uses exactly **five layers**.
* The AI Layer contains three logical sub-layers:

  * Coordinator Layer
  * Knowledge Layer
  * Writing & Publication Layer
* The system contains one Orchestration Agent.
* Specialized agents do not directly control other agents.
* The Platform Layer manages persistent project context and memory.
* AI agents access project information through the Project Context Manager.
* Academic information depends on third-party services.
* LLM reasoning may use external or local models.
* The architecture is not being replaced by another architectural style.

---

# 8.1 Frozen Architecture Statement

The architecture is now considered **frozen** at the structural level.

Future changes may modify:

* Agent prompts
* Agent implementation
* Models
* APIs
* Database implementation
* UI components
* Platform services

but shall **not change the fundamental architecture** without a formal architecture revision.

The fixed structure is:

```text
                 Five-Layer Architecture
                          │
       ┌──────────────────┼──────────────────┐
       ▼                  ▼                  ▼
 Presentation       Application            AI
                                          │
                               ┌──────────┼──────────┐
                               ▼          ▼          ▼
                         Coordinator Knowledge Writing
                                                   &
                                               Publication
                               │
                               ▼
                            Platform
                               │
                               ▼
                       External Services
```

This becomes the architectural baseline for the remainder of the project.

---

# 9. Five-Layer System Architecture

The **Five-Layer Enterprise Architecture remains unchanged** from SAD Version 1.0.

The update in Version 2.0 adds the mechanisms required for **goal-driven, adaptive, iterative, and condition-based agent execution** within the existing AI Layer.

No new architectural layer is introduced.

The five layers remain:

1. Presentation Layer
2. Application Layer
3. AI Layer
4. Platform Layer
5. External Services Layer

---

# 9.1 Overall System Architecture

```text
┌───────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                         │
│---------------------------------------------------------------│
│ Tauri Desktop Application                                     │
│ React UI                                                      │
│ TypeScript Components                                         │
│ Workspace Explorer | Chat | Document Viewer | Dashboard       │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│                     APPLICATION LAYER                         │
│---------------------------------------------------------------│
│ API Gateway                                                   │
│ Authentication Service                                        │
│ Session Manager                                               │
│ Request Validation                                            │
│ Request Routing                                               │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────┐
│                          AI LAYER                              │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                 COORDINATOR LAYER                        │  │
│  │                                                          │  │
│  │             Orchestration Agent                          │  │
│  │                                                          │  │
│  │  Goal Understanding                                      │  │
│  │  Planning                                                │  │
│  │  Agent Selection                                         │  │
│  │  Observation                                             │  │
│  │  Evaluation                                              │  │
│  │  Replanning                                              │  │
│  │  Goal Completion                                         │  │
│  └─────────────────────────────┬────────────────────────────┘  │
│                                │                               │
│              ┌─────────────────┴─────────────────┐             │
│              ▼                                   ▼             │
│  ┌────────────────────────┐      ┌────────────────────────┐    │
│  │    KNOWLEDGE LAYER     │      │ WRITING & PUBLICATION  │    │
│  │                        │      │        LAYER           │    │
│  │ Literature Search      │      │ Outline Generation     │    │
│  │ Paper Analysis         │      │ Academic Writing       │    │
│  │ Literature Review      │      │ Citation               │    │
│  │ Research Gap           │      │ Conference Recomm.     │    │
│  │                        │      │ Journal Recomm.        │    │
│  │                        │      │ Reviewer Simulation    │    │
│  └────────────────────────┘      └────────────────────────┘    │
└───────────────────────────────┬────────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│                       PLATFORM LAYER                          │
│---------------------------------------------------------------│
│ Project Context Manager                                       │
│                                                               │
│ Workspace Services                                            │
│ Knowledge Services                                            │
│ Memory Services                                               │
│ Workflow State Services                                       │
│ Storage Services                                              │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│                    EXTERNAL SERVICES                          │
│---------------------------------------------------------------│
│ LLM Providers                                                 │
│ Academic APIs                                                 │
│ Semantic Scholar | CrossRef | arXiv | OpenAlex                │
└───────────────────────────────────────────────────────────────┘
```

The existing architectural structure is preserved.

The main addition is **Workflow State Services** within the existing Platform Layer.

This is not a new layer. It is a Platform Layer capability required to persist the state of an adaptive workflow.

---

# 9.2 Presentation Layer

## Purpose

The Presentation Layer provides the desktop interface through which researchers interact with the system.

The implementation remains:

* Tauri
* React
* TypeScript

---

## Responsibilities

The Presentation Layer shall:

* Display the research workspace.
* Allow users to select and open projects.
* Display project files.
* Accept research requests.
* Display agent-generated results.
* Display workflow progress.
* Display intermediate results where appropriate.
* Display execution status.
* Allow users to cancel autonomous execution.
* Allow users to provide additional instructions.
* Display errors and recovery information.
* Allow users to approve important generated content.
* Export generated research artifacts.

---

# 9.2.1 Agentic Workflow UI

The desktop application should provide visibility into autonomous execution.

For example:

```text
Research Goal
     │
     ▼
● Planning
     │
     ▼
● Literature Search
     │
     ▼
● Paper Analysis
     │
     ▼
● Evaluating Results
     │
     ▼
● Additional Research Required
     │
     ▼
● Literature Search Again
```

The user does not necessarily need to interact with every step, but should be able to understand what the system is doing.

---

# 9.2.2 User Control

The Presentation Layer shall allow the researcher to:

* Start a research task.
* Pause or cancel execution where supported.
* Review intermediate results.
* Provide additional instructions.
* Accept or reject generated content.
* Resume an interrupted workflow.

The system therefore remains autonomous while preserving human oversight.

---

# 9.3 Application Layer

## Purpose

The Application Layer acts as the controlled communication boundary between the Presentation Layer and the AI/Platform infrastructure.

The existing Application Layer remains unchanged structurally.

---

## Components

### API Gateway

Responsible for:

* Receiving requests.
* Routing requests.
* Returning responses.
* Managing API-level errors.

---

### Authentication Service

Responsible for:

* User authentication.
* Authorization.
* Session validation.

---

### Session Manager

Responsible for:

* Active session state.
* User-session association.
* Session lifecycle.

---

### Request Validation

Responsible for validating:

* User inputs.
* Workspace identifiers.
* Task parameters.
* Required request fields.

---

### Request Router

Routes validated requests to the appropriate AI/Application service.

---

# 9.3.1 Agentic Request Handling

A request is no longer treated simply as:

```text
Request → Fixed Function → Response
```

Instead, the Application Layer passes the research objective to the AI Layer:

```text
User Request
     │
     ▼
Request Validation
     │
     ▼
Orchestration Agent
     │
     ▼
Goal Understanding
     │
     ▼
Adaptive Execution
```

The Application Layer remains responsible for request handling; the AI Layer remains responsible for intelligent workflow decisions.

---

# 9.4 AI Layer

The AI Layer remains the core intelligence layer.

It contains three logical sub-layers:

```text
AI Layer
   │
   ├── Coordinator Layer
   │       └── Orchestration Agent
   │
   ├── Knowledge Layer
   │       ├── Literature Search
   │       ├── Paper Analysis
   │       ├── Literature Review
   │       └── Research Gap
   │
   └── Writing & Publication Layer
           ├── Outline Generation
           ├── Academic Writing
           ├── Citation
           ├── Conference Recommendation
           ├── Journal Recommendation
           └── Reviewer Simulation
```

The number and responsibilities of agents remain unchanged.

---

# 9.5 Coordinator Layer

## Orchestration Agent

The Orchestration Agent is the central workflow controller.

Its architectural responsibility is now broader than simple task sequencing.

It is responsible for:

1. Understanding the research goal.
2. Determining success criteria.
3. Creating an initial plan.
4. Selecting appropriate agents.
5. Requesting relevant context.
6. Dispatching tasks.
7. Observing agent results.
8. Evaluating intermediate results.
9. Determining whether progress is sufficient.
10. Repeating tasks when required.
11. Adding new tasks when required.
12. Skipping unnecessary tasks.
13. Executing independent tasks in parallel.
14. Replanning when necessary.
15. Determining when the goal is sufficiently satisfied.
16. Returning the final result.

---

# 9.5.1 Orchestration Control Loop

The core AI control loop is:

```text
                ┌───────────────────────┐
                │      Research Goal    │
                └───────────┬───────────┘
                            │
                            ▼
                       Understand
                            │
                            ▼
                          Plan
                            │
                            ▼
                     Select Agent(s)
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
                 ┌──────────┼──────────┐
                 │          │          │
                 ▼          ▼          ▼
              Continue    Replan     Complete
                 │          │          │
                 │          │          ▼
                 │          │         Finish
                 │          │
                 │          ▼
                 │       New Plan
                 │          │
                 └──────────┴──────────────► Execute
```

This control loop is the primary architectural mechanism that makes the workflow adaptive.

---

# 9.5.2 Planning

The Orchestration Agent creates an initial plan based on:

* User objective.
* Workspace context.
* Available agents.
* Existing research knowledge.
* Success criteria.

Example:

```text
Goal:
Identify research gaps in privacy-preserving healthcare AI.

Initial Plan:

1. Search literature
2. Analyze relevant papers
3. Synthesize literature
4. Identify gaps
5. Evaluate evidence
```

This plan is not immutable.

---

# 9.5.3 Observation

After an agent completes its task, the Orchestration Agent observes:

* Result.
* Evidence.
* Confidence.
* Missing information.
* Errors.
* Recommendations.
* Progress toward the goal.

---

# 9.5.4 Evaluation

The Orchestration Agent evaluates whether the output is sufficient.

For example:

```text
Research Gap Result

Candidate Gap: Healthcare dataset privacy
Evidence: Moderate
Confidence: Medium

Evaluation:
Additional literature required.
```

The workflow may then change.

---

# 9.5.5 Replanning

The Orchestration Agent can modify the existing plan:

```text
Original Plan
     │
     ▼
Gap Identification
     │
     ▼
Evidence Insufficient
     │
     ▼
Replanning
     │
     ▼
Additional Literature Search
     │
     ▼
Paper Analysis
     │
     ▼
Gap Identification Again
```

---

# 9.5.6 Goal Completion

The workflow ends when the Orchestration Agent determines that the defined success criteria have been sufficiently satisfied.

The system should not simply stop because the predefined list of agents has finished.

Instead:

```text
All Required Evidence Available?
        │
   ┌────┴────┐
   │         │
  Yes        No
   │         │
   ▼         ▼
Complete    Replan
```

This distinction is central to the agentic architecture.

---

# 9.6 Knowledge Layer

The Knowledge Layer remains unchanged in terms of agent inventory.

It contains:

* Literature Search Agent
* Paper Analysis Agent
* Literature Review Agent
* Research Gap Agent

These agents remain specialized executors.

They do not control the workflow.

---

# 9.6.1 Knowledge Layer Execution

The Orchestration Agent may dynamically determine the required path.

### Example 1 — Standard

```text
Search
 ↓
Analysis
 ↓
Review
 ↓
Research Gap
```

### Example 2 — Existing Workspace

```text
Existing Research
 ↓
Paper Analysis
 ↓
Research Gap
```

### Example 3 — Iterative

```text
Search
 ↓
Analysis
 ↓
Research Gap
 ↓
Evidence Insufficient
 ↓
Search Again
 ↓
Analysis Again
 ↓
Research Gap Again
```

The architecture supports all three without changing the underlying components.

---

# 9.7 Writing & Publication Layer

The Writing & Publication Layer also remains unchanged in agent inventory.

It contains:

* Outline Generation Agent
* Academic Writing Agent
* Citation Agent
* Conference Recommendation Agent
* Journal Recommendation Agent
* Reviewer Simulation Agent

---

# 9.7.1 Adaptive Writing Workflow

For example:

```text
Research Outline
      │
      ▼
Academic Writing
      │
      ▼
Reviewer Simulation
      │
      ▼
Evaluation
      │
 ┌────┴─────┐
 ▼          ▼
Acceptable  Methodology Issue
              │
              ▼
        Additional Analysis
              │
              ▼
        Academic Writing
              │
              ▼
        Reviewer Simulation
```

The reviewer does not directly invoke the writing agent.

The Orchestration Agent interprets the review and determines the next action.

---

# 9.8 Platform Layer

The Platform Layer remains the infrastructure foundation of the system.

Existing services remain:

* Project Context Manager
* Workspace Services
* Knowledge Services
* Memory Services
* Storage Services

The only architectural addition is a **Workflow State capability** within the Platform Layer.

---

# 9.8.1 Workflow State Service

The Workflow State Service stores the state of an autonomous research workflow.

It maintains information such as:

```text
Workflow ID
Workspace ID
Research Goal
Success Criteria
Current Plan
Current Task
Completed Tasks
Pending Tasks
Agent Results
Evaluation Results
Evidence
Unresolved Questions
Iteration Number
Workflow Status
```

Possible workflow states include:

```text
CREATED
PLANNING
RUNNING
WAITING
EVALUATING
REPLANNING
PAUSED
COMPLETED
CANCELLED
FAILED
```

---

# 9.8.2 Why Workflow State Belongs in the Platform Layer

Workflow state is persistent system information.

Therefore it should not be maintained inside an AI agent's internal state.

The separation becomes:

```text
AI Layer
    │
    │ Reasoning
    ▼
Orchestration Agent
    │
    │ Workflow decisions
    ▼
Platform Layer
    │
    │ Persistent state
    ▼
Workflow State Service
```

This preserves the principle of **stateless AI agents**.

---

# 9.9 Updated Platform Interaction

The AI Layer interacts with the Platform Layer as follows:

```text
                 AI Layer
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
   Context Request      Workflow State
          │                   │
          ▼                   ▼
Project Context       Workflow State
   Manager                Service
          │                   │
          └─────────┬─────────┘
                    ▼
              Platform Layer
```

The Orchestration Agent therefore has access to both:

* **Knowledge about the project**
* **Knowledge about the current workflow**

These are different concepts and should remain separate.

---

# 9.10 High-Level Component Architecture

The complete component architecture becomes:

```text
                         Researcher
                             │
                             ▼
                  ┌─────────────────────┐
                  │   Tauri Desktop UI  │
                  │ React + TypeScript  │
                  └──────────┬──────────┘
                             │
                             ▼
                  ┌─────────────────────┐
                  │     API Gateway     │
                  └──────────┬──────────┘
                             │
                             ▼
              ┌──────────────────────────────┐
              │      Orchestration Agent     │
              │                              │
              │ Goal Understanding           │
              │ Planning                     │
              │ Agent Selection              │
              │ Observation                  │
              │ Evaluation                   │
              │ Replanning                   │
              │ Goal Completion              │
              └──────────────┬───────────────┘
                             │
              ┌──────────────┴──────────────┐
              ▼                             ▼
      ┌──────────────────┐        ┌──────────────────────┐
      │ Knowledge Layer  │        │ Writing & Publication│
      │                  │        │ Layer                │
      │ 4 Agents         │        │ 6 Agents             │
      └─────────┬────────┘        └──────────┬───────────┘
                │                            │
                └────────────┬───────────────┘
                             ▼
                 ┌─────────────────────────┐
                 │ Project Context Manager │
                 └────────────┬────────────┘
                              │
           ┌──────────────────┼──────────────────┐
           ▼                  ▼                  ▼
      Workspace          Knowledge           Memory
      Services           Services            Services
           │                  │                  │
           └──────────────────┼──────────────────┘
                              ▼
                    Workflow State Service
                              │
                              ▼
                       Storage Services
                              │
                              ▼
                    External Services
```

---

# 9.11 Architectural Responsibility Boundary

A very important distinction is maintained:

| Responsibility           | Component               |
| ------------------------ | ----------------------- |
| Understand user goal     | Orchestration Agent     |
| Create plan              | Orchestration Agent     |
| Select next agent        | Orchestration Agent     |
| Execute specialized task | Specialized Agent       |
| Retrieve project context | Project Context Manager |
| Persist workflow state   | Workflow State Service  |
| Store project knowledge  | Memory Services         |
| Parse files              | File Parser             |
| Generate embeddings      | Embedding Engine        |
| Store metadata           | PostgreSQL              |
| Store semantic vectors   | Vector Database         |
| Perform LLM inference    | LLM Provider            |
| Retrieve academic papers | Academic APIs           |

This prevents responsibility from becoming mixed between agents and infrastructure.

---

# 9.12 Updated Architectural Principle

The previous architecture can be summarized as:

> **AI agents perform specialized reasoning while the Platform Layer provides infrastructure and context.**

The updated architecture adds:

> **The Orchestration Agent continuously evaluates the state of the research objective and determines the next appropriate action.**

Together:

```text
Platform
   ↓
Provides Context + State
   ↓
Orchestrator
   ↓
Makes Workflow Decision
   ↓
Specialized Agent
   ↓
Produces Result
   ↓
Platform Stores Result
   ↓
Orchestrator Evaluates
   ↓
Continue / Replan / Finish
```

---

# 15. Platform Layer Architecture

The **Platform Layer** provides the infrastructure required by the AI agents and application services.

The architecture of this layer remains unchanged except for the addition of **Workflow State Management**, which is required to support the adaptive agentic execution model.

The Platform Layer contains:

1. Project Context Manager
2. Workspace Services
3. Knowledge Services
4. Memory Services
5. Workflow State Services
6. Storage Services

The Platform Layer does not perform research reasoning.

Its responsibility is to provide reliable infrastructure and relevant information to the AI Layer.

---

# 15.1 Platform Layer Overview

```text
┌──────────────────────────────────────────────────────────────┐
│                       PLATFORM LAYER                        │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │              Project Context Manager                  │  │
│  └──────────────────────────┬─────────────────────────────┘  │
│                             │                                │
│       ┌─────────────────────┼─────────────────────┐          │
│       ▼                     ▼                     ▼          │
│ ┌─────────────┐      ┌─────────────┐      ┌─────────────┐   │
│ │  Workspace  │      │  Knowledge  │      │   Memory    │   │
│ │  Services   │      │  Services   │      │  Services   │   │
│ └──────┬──────┘      └──────┬──────┘      └──────┬──────┘   │
│        │                    │                    │           │
│        └────────────────────┼────────────────────┘           │
│                             ▼                                │
│                    ┌──────────────────┐                      │
│                    │ Workflow State   │                      │
│                    │    Services      │                      │
│                    └────────┬─────────┘                      │
│                             ▼                                │
│                    ┌──────────────────┐                      │
│                    │ Storage Services │                      │
│                    └──────────────────┘                      │
└──────────────────────────────────────────────────────────────┘
```

---

# 15.2 Project Context Manager

The **Project Context Manager (PCM)** remains one of the most important Platform Layer components.

Its purpose is to provide AI agents with relevant information from the user's research workspace.

It acts as the controlled gateway between:

```text
AI Layer
    ↓
Project Context Manager
    ↓
Workspace / Knowledge / Memory
```

---

# 15.2.1 Responsibilities

The Project Context Manager shall:

* Manage project context.
* Retrieve relevant files.
* Retrieve relevant research knowledge.
* Retrieve previous agent results.
* Retrieve relevant workflow information.
* Construct task-specific context packages.
* Prevent unnecessary context from being passed to agents.
* Respect workspace permissions.
* Maintain context relevance.
* Support incremental context updates.

---

# 15.2.2 Context Sources

The PCM may obtain context from:

### Workspace

* PDFs
* DOCX
* TXT
* Markdown
* Source code
* Datasets
* Notes
* Generated documents

### Knowledge Store

* Paper metadata
* Paper summaries
* Research findings
* Literature reviews
* Research gaps

### Memory

* Project decisions
* Previous results
* User preferences
* Conversation context

### Workflow State

* Current goal
* Current plan
* Current task
* Completed tasks
* Pending tasks
* Evaluation results
* Unresolved questions

---

# 15.2.3 Context Retrieval Flow

```text
Agent Task
    │
    ▼
Context Request
    │
    ▼
Project Context Manager
    │
    ├──────────► Workspace
    │
    ├──────────► Knowledge Store
    │
    ├──────────► Memory
    │
    └──────────► Workflow State
                    │
                    ▼
             Context Assembly
                    │
                    ▼
              Relevant Context
                    │
                    ▼
                 AI Agent
```

---

# 15.3 Workspace Services

Workspace Services manage the user's selected research project directory.

This capability is particularly important because the application is **desktop-first using Tauri**.

---

# 15.3.1 Responsibilities

Workspace Services shall:

* Create workspaces.
* Open existing project folders.
* Monitor workspace files.
* Detect file changes.
* Import research resources.
* Manage workspace metadata.
* Provide controlled filesystem access.
* Trigger indexing operations.
* Maintain workspace isolation.

---

# 15.3.2 Workspace Model

Conceptually:

```text
Workspace
│
├── Research Papers
├── Notes
├── Source Code
├── Datasets
├── Documents
├── Generated Research
└── Workspace Metadata
```

The exact physical folder structure remains controlled by the user.

The system should not require the user to reorganize their existing research project unnecessarily.

---

# 15.3.3 File Access

The Tauri desktop application provides access to the user's selected folder.

However, AI agents do not receive unrestricted filesystem access.

Instead:

```text
Tauri
  ↓
Workspace Service
  ↓
File Parser / Indexer
  ↓
Context Manager
  ↓
AI Agent
```

This preserves both:

* Desktop-level project access.
* Controlled AI-level context access.

---

# 15.4 Workspace Indexing

When a workspace is opened or files are imported, the system indexes relevant resources.

The indexing pipeline remains:

```text
File
 │
 ▼
File Detection
 │
 ▼
File Type Identification
 │
 ▼
Parser
 │
 ▼
Text / Metadata Extraction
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
Metadata Storage
```

---

# 15.4.1 Incremental Indexing

The system should not reprocess every file whenever the workspace changes.

Instead:

```text
Workspace Change
      │
      ▼
Detect Modified Files
      │
      ├── Unchanged ──► Ignore
      │
      ├── New ────────► Index
      │
      └── Modified ───► Re-index
```

This reduces:

* Processing time
* Embedding costs
* Storage operations
* Unnecessary computation

---

# 15.4.2 Supported Content

Version 1 should primarily support:

* PDF
* DOCX
* TXT
* Markdown
* Common source-code files

Other file formats may be added later.

---

# 15.5 Knowledge Services

Knowledge Services manage research information retrieved from external academic sources and processed by the system.

Responsibilities include:

* Academic metadata retrieval.
* Paper storage.
* Duplicate detection.
* Paper metadata normalization.
* Research-source management.
* Search result management.

---

# 15.5.1 Academic Retrieval

The Knowledge Services layer provides controlled access to:

* Semantic Scholar
* CrossRef
* arXiv
* OpenAlex

The Literature Search Agent does not need to know the implementation details of these APIs.

Instead:

```text
Literature Search Agent
          │
          ▼
Knowledge Service
          │
          ▼
Academic API
```

This keeps external integrations outside the AI reasoning logic.

---

# 15.6 Memory Services

Memory Services provide persistent information required across research sessions.

Memory is divided conceptually into:

```text
Memory Services
│
├── Conversation Memory
├── Project Memory
├── Research Knowledge
└── Agent Result Memory
```

Workflow state is managed separately by the Workflow State Service.

---

# 15.6.1 Project Memory

Project Memory may contain:

* Research topic.
* Research objectives.
* Important decisions.
* Research findings.
* Approved research directions.
* Relevant notes.

---

# 15.6.2 Agent Result Memory

Agent outputs that are useful for future tasks may be persisted.

Examples:

* Paper analyses.
* Literature reviews.
* Research gap reports.
* Reviewer reports.
* Citation records.

---

# 15.6.3 Memory Retrieval

Memory retrieval should be relevance-based.

The system should avoid providing all historical project information to every agent.

```text
Agent
 │
 ▼
Memory Query
 │
 ▼
Relevant Memory
 │
 ▼
Context Manager
 │
 ▼
Agent
```

---

# 15.7 Workflow State Services

This is the primary Platform Layer enhancement introduced for the new agentic architecture.

The **Workflow State Service** maintains the persistent state of an autonomous research workflow.

---

# 15.7.1 Purpose

The service allows the system to remember:

* What the user asked for.
* What the system planned.
* What agents have already executed.
* What results were obtained.
* What evaluations were performed.
* What remains unresolved.
* What the next possible actions are.

---

# 15.7.2 Workflow State Model

Conceptually:

```text
Workflow
│
├── Workflow ID
├── Workspace ID
├── Research Goal
├── Success Criteria
│
├── Current Plan
│
├── Current Task
├── Completed Tasks
├── Pending Tasks
│
├── Agent Results
├── Evidence
├── Evaluation Results
├── Unresolved Questions
│
├── Iteration Count
├── Confidence
└── Status
```

---

# 15.7.3 Workflow Status

The workflow can move through:

```text
CREATED
   ↓
PLANNING
   ↓
RUNNING
   ↓
OBSERVING
   ↓
EVALUATING
   ↓
   ├───────────────┐
   ▼               ▼
REPLANNING      COMPLETED
   │
   ▼
RUNNING
```

Additional terminal states:

```text
PAUSED
CANCELLED
FAILED
```

---

# 15.7.4 Workflow State Example

Suppose the user asks:

> Identify research gaps in federated learning for healthcare.

The state may initially be:

```text
Goal:
Identify research gaps in federated learning for healthcare.

Status:
PLANNING

Plan:
1. Search literature
2. Analyze papers
3. Synthesize literature
4. Identify gaps
5. Evaluate gaps
```

After execution:

```text
Status:
EVALUATING

Completed:
✓ Literature Search
✓ Paper Analysis
✓ Literature Review
✓ Research Gap

Evaluation:
Evidence insufficient

Next Action:
Additional targeted search
```

The state is then updated:

```text
Status:
REPLANNING
```

---

# 15.7.5 Why State Must Be Persistent

Without persistent workflow state, the system would struggle with:

* Long-running tasks.
* Application restarts.
* User interruptions.
* Agent failures.
* Multiple iterations.
* Resume operations.

With workflow state:

```text
Application Restart
       │
       ▼
Load Workflow State
       │
       ▼
Determine Last Valid State
       │
       ▼
Resume / Inform User
```

---

# 15.8 Context and Workflow State

Context and workflow state are related but different.

### Context

Answers:

> **What information does the agent need?**

### Workflow State

Answers:

> **What has the system done and what should happen next?**

Example:

```text
Context:
5 relevant papers
+ literature review
+ research gap evidence

Workflow State:
Gap evaluation completed
Evidence insufficient
Next action = targeted literature search
```

Both are required for reliable autonomous execution.

---

# 15.9 Workflow State and Orchestration

The Orchestration Agent interacts with the Workflow State Service throughout execution.

```text
              Orchestration Agent
                       │
             ┌─────────┴─────────┐
             ▼                   ▼
       Read Workflow         Update Workflow
          State                  State
             │                   │
             └─────────┬─────────┘
                       ▼
                Workflow State
                    Service
```

---

# 15.9.1 Before Agent Execution

The Orchestration Agent:

1. Reads current workflow state.
2. Determines current objective.
3. Selects the next agent.
4. Constructs the task.

---

# 15.9.2 After Agent Execution

The Orchestration Agent:

1. Receives the agent result.
2. Evaluates the result.
3. Updates workflow state.
4. Determines the next action.

---

# 15.10 Adaptive Workflow State

The workflow state allows the plan to evolve.

```text
Initial Plan
     │
     ▼
Execute
     │
     ▼
Result
     │
     ▼
Evaluate
     │
     ▼
State Update
     │
     ▼
Replan
     │
     ▼
Updated Plan
```

The current plan is therefore treated as **state**, not hard-coded application logic.

---

# 15.11 Storage Architecture

The system uses different storage mechanisms according to data type.

```text
                    Storage Layer
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   PostgreSQL       Vector DB        File System
        │                │                │
        ▼                ▼                ▼
 Metadata          Embeddings         Research Files
 Users             Semantic Search    Project Files
 Workflows         Context Retrieval  Documents
 Agent Results
```

---

# 15.11.1 PostgreSQL

PostgreSQL is responsible for structured information such as:

* User information.
* Workspace metadata.
* Workflow state.
* Agent execution metadata.
* Research metadata.
* Citation records.
* System configuration.

---

# 15.11.2 Vector Database

The Vector Database stores:

* Document embeddings.
* Research-paper embeddings.
* Semantic chunks.
* Relevant project knowledge.

It enables semantic retrieval.

---

# 15.11.3 Local File System

The user's selected project folder remains the authoritative location for project files.

The system should not unnecessarily duplicate the user's complete project directory into the application database.

---

# 15.12 Context Retrieval Architecture

The updated context retrieval architecture is:

```text
                Agent Task
                    │
                    ▼
           Context Request
                    │
                    ▼
        Project Context Manager
                    │
       ┌────────────┼────────────┐
       ▼            ▼            ▼
    Vector DB   PostgreSQL   File System
       │            │            │
       └────────────┼────────────┘
                    ▼
             Context Ranking
                    │
                    ▼
             Context Assembly
                    │
                    ▼
             Task Context
                    │
                    ▼
                  Agent
```

---

# 15.12.1 Context Ranking

Relevant information should be prioritized according to:

1. Current research objective.
2. Current task.
3. Current workflow state.
4. Semantic relevance.
5. Source reliability.
6. Recency where applicable.

---

# 15.13 Agent Context Isolation

Each agent receives a task-specific context package.

Example:

```text
Research Gap Agent
       │
       ▼
Context Request
       │
       ├── Literature Review
       ├── Paper Analyses
       ├── Research Goal
       ├── Research Questions
       └── Previous Gap Results
```

It does not automatically receive:

* Entire workspace.
* Entire conversation history.
* Unrelated source files.
* Unrelated agent outputs.

---

# 15.14 Platform Layer Security Boundary

The Platform Layer acts as a security boundary between the AI system and the user's local project.

```text
AI Agent
   │
   X
Direct File Access
   │
   ▼
Project Context Manager
   │
   ▼
Permission Validation
   │
   ▼
Workspace Service
   │
   ▼
Authorized File
```

This prevents unrestricted filesystem access by AI agents.

---

# 15.15 Workspace Recovery

If the application unexpectedly closes:

```text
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

The system should avoid automatically repeating a task whose successful result has already been persisted.

---

# 15.16 Platform Layer Design Principle

The Platform Layer follows:

> **Infrastructure should provide reliable context, memory, state, storage, and workspace services without making research decisions.**

Therefore:

```text
Platform:
"What information and state are available?"

Orchestrator:
"What should the system do next?"

Specialized Agent:
"How should this specific research task be performed?"
```

This separation is maintained throughout the architecture.

---

# 16. Workspace Indexing Architecture

The Workspace Indexing subsystem converts the user's local research workspace into searchable, structured knowledge that can be used by the AI agents.

The architecture remains unchanged from the previous SAD. The update focuses on making indexing work reliably with the **Project Context Manager** and the new adaptive agentic workflow.

---

# 16.1 Indexing Architecture

```text
                    User Workspace
                          │
                          ▼
                 Workspace Service
                          │
                          ▼
                  File Change Detector
                          │
             ┌────────────┼────────────┐
             ▼            ▼            ▼
           New          Modified     Deleted
           File           File         File
             │            │            │
             └────────────┼────────────┘
                          ▼
                    File Parser
                          │
                          ▼
                 Content Extraction
                          │
                          ▼
                      Chunking
                          │
                          ▼
                  Embedding Engine
                          │
                          ▼
                   Vector Database
                          │
                          ▼
                   Metadata Store
                          │
                          ▼
                Project Context Manager
```

---

# 16.2 File Change Detection

The Workspace Service monitors the selected research workspace for changes.

Changes include:

* New files.
* Modified files.
* Deleted files.
* Renamed files where detectable.

The system should process only the affected resources.

---

# 16.3 File Parsing

The File Parser extracts usable information from supported formats.

Examples:

| File Type   | Processing                 |
| ----------- | -------------------------- |
| PDF         | Text + metadata extraction |
| DOCX        | Document text + structure  |
| TXT         | Plain text                 |
| Markdown    | Text + headings            |
| Source Code | Code text + metadata       |

The extracted content is then passed to the indexing pipeline.

---

# 16.4 Content Chunking

Large documents should be divided into smaller semantic chunks.

```text
Document
   │
   ▼
Text Extraction
   │
   ▼
Semantic Chunking
   │
   ├── Chunk 1
   ├── Chunk 2
   ├── Chunk 3
   └── ...
```

Chunking allows the Context Manager to retrieve only the relevant portions of a document.

---

# 16.5 Embedding Generation

Each relevant chunk is converted into a vector representation.

```text
Text Chunk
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

The embedding layer may use an external embedding provider or another supported implementation.

The specific provider is an implementation decision and does not alter the architecture.

---

# 16.6 Metadata Storage

Alongside embeddings, the system stores metadata such as:

* File ID
* Workspace ID
* File path
* File type
* Chunk ID
* Source document
* Creation/modification information
* Indexing status

This metadata allows the Context Manager to identify where retrieved information originated.

---

# 16.7 Incremental Indexing

The system should maintain an index state for each file.

Conceptually:

```text
File
 │
 ├── Hash / Version
 ├── Last Indexed Version
 └── Index Status
```

When a file changes:

```text
Current Version
      │
      ▼
Compare With Indexed Version
      │
 ┌────┴────┐
 ▼         ▼
Same      Changed
 │          │
 ▼          ▼
Skip      Re-index
```

This prevents unnecessary processing.

---

# 16.8 Indexing and Agentic Execution

Workspace indexing is normally an infrastructure process and does not require the Orchestration Agent.

However, indexing status may influence agent execution.

For example:

```text
User Goal
   │
   ▼
Orchestrator
   │
   ▼
Context Request
   │
   ▼
Project Context Manager
   │
   ▼
Workspace Not Fully Indexed
   │
   ▼
Request Indexing
   │
   ▼
Indexing Complete
   │
   ▼
Context Retrieval
   │
   ▼
Agent Execution
```

The Orchestration Agent may therefore wait for required context to become available before executing a task.

---

# 16.9 Indexing Failure

If a file cannot be indexed:

* Record the failure.
* Preserve the original file.
* Continue indexing other files.
* Mark the file as unavailable.
* Inform the Context Manager.
* Notify the Orchestration Agent if the file is required for the current task.

Example:

```text
PDF Parsing Failure
       │
       ▼
Mark File Unavailable
       │
       ▼
Continue Other Files
       │
       ▼
Context Request
       │
       ▼
Required File Missing?
    /          \
  No            Yes
  │              │
  ▼              ▼
Continue      Replan /
              User
```

---

# 16.10 Indexing Security

The indexing subsystem shall:

* Operate only on user-authorized workspaces.
* Respect workspace boundaries.
* Avoid indexing files outside the selected workspace unless explicitly authorized.
* Preserve file permissions.
* Avoid exposing unrelated files to agents.

---

# 17. AI Layer Architecture

The AI Layer is the primary reasoning layer of the system.

It consists of:

```text
AI Layer
│
├── Coordinator Layer
│       └── Orchestration Agent
│
├── Knowledge Layer
│       ├── Literature Search Agent
│       ├── Paper Analysis Agent
│       ├── Literature Review Agent
│       └── Research Gap Agent
│
└── Writing & Publication Layer
        ├── Outline Generation Agent
        ├── Academic Writing Agent
        ├── Citation Agent
        ├── Conference Recommendation Agent
        ├── Journal Recommendation Agent
        └── Reviewer Simulation Agent
```

The AI Layer therefore contains **11 agents**.

---

# 17.1 AI Layer Interaction Model

```text
                       AI Layer
                          │
                          ▼
                 Orchestration Agent
                          │
             ┌────────────┼────────────┐
             ▼            ▼            ▼
         Knowledge      Writing     Publication
           Agent         Agent         Agent
             │            │            │
             └────────────┼────────────┘
                          ▼
                 Result Evaluation
                          │
                  ┌───────┴───────┐
                  ▼               ▼
              Continue          Replan
```

The Orchestration Agent is the only workflow-level controller.

---

# 17.2 Agent Registry

The AI Layer uses an **Agent Registry** to maintain information about available agents.

The Agent Registry allows the Orchestration Agent to determine which agents are capable of performing a particular task.

---

# 17.2.1 Registry Information

The registry maintains information such as:

```text
Agent ID
Agent Name
Agent Version
Agent Layer
Capabilities
Required Inputs
Supported Outputs
Available Tools
Context Requirements
Status
```

Example:

```text
Agent:
ResearchGapAgent

Capabilities:
- Research Gap Identification
- Limitation Analysis
- Evidence Evaluation

Required Context:
- Literature Review
- Paper Analysis
- Research Goal
```

---

# 17.2.2 Agent Discovery

The Orchestration Agent can query the registry:

```text
Current Objective
      │
      ▼
Agent Registry
      │
      ▼
Find Capable Agents
      │
      ▼
Evaluate Candidates
      │
      ▼
Select Agent
```

This prevents the Orchestrator from depending on a hard-coded sequence of agents.

---

# 17.3 Agent Execution Engine

The **Agent Execution Engine** is responsible for executing standardized agent tasks.

It acts as the runtime boundary between the Orchestration Agent and specialized agents.

```text
Orchestration Agent
        │
        ▼
Agent Execution Engine
        │
        ▼
Selected Agent
        │
        ▼
Tools / LLM
        │
        ▼
Agent Result
        │
        ▼
Agent Execution Engine
        │
        ▼
Orchestration Agent
```

---

# 17.3.1 Responsibilities

The Agent Execution Engine shall:

* Receive agent execution requests.
* Validate task requests.
* Retrieve required context.
* Invoke the selected agent.
* Manage tool calls.
* Track execution status.
* Validate outputs.
* Handle timeouts.
* Capture errors.
* Return structured results.

---

# 17.4 Standard Agent Interface

Every specialized agent shall follow a common conceptual interface.

```text
Agent
│
├── initialize()
├── validate_input()
├── retrieve_context()
├── execute()
├── validate_output()
└── return_result()
```

The exact programming interface will be defined later in the TDD.

The SAD only defines the architectural contract.

---

# 17.5 Agent Task Request

The Execution Engine receives requests conceptually structured as:

```text
Agent Task

Workflow ID
Task ID
Workspace ID

Research Goal
Current Objective

Agent
Task Description

Context
Previous Results

Constraints
Expected Output
```

---

# 17.6 Agent Result

The agent returns:

```text
Agent Result

Task ID
Status

Result
Evidence
Sources

Confidence

Missing Information
Issues
Recommendations

Execution Metadata
```

---

# 17.7 Agent Execution States

Individual agent tasks may use:

```text
QUEUED
RUNNING
COMPLETED
PARTIAL
FAILED
CANCELLED
TIMEOUT
```

The Workflow State Service stores the persistent representation of these states.

---

# 18. Agentic Execution Architecture

This section defines the most important architectural update in SAD Version 2.0.

The system does **not** use a fixed pipeline such as:

```text
Search → Analyze → Review → Gap → Write
```

Instead, the Orchestration Agent dynamically determines the execution path.

---

# 18.1 Goal-Driven Execution

The workflow begins with a goal rather than a predefined sequence.

```text
                    User Goal
                       │
                       ▼
               Goal Understanding
                       │
                       ▼
                Success Criteria
                       │
                       ▼
                     Plan
```

---

# 18.2 Task Decomposition

The Orchestration Agent decomposes the goal into tasks.

Example:

```text
Goal:
Identify a research gap.

Tasks:
1. Find relevant literature.
2. Analyze research approaches.
3. Compare findings.
4. Identify limitations.
5. Evaluate candidate gaps.
```

These tasks are initially proposed, not permanently fixed.

---

# 18.3 Dynamic Agent Selection

For each task, the Orchestrator identifies capable agents through the Agent Registry.

```text
Task
 │
 ▼
Agent Registry
 │
 ▼
Candidate Agents
 │
 ▼
Capability Evaluation
 │
 ▼
Selected Agent
```

---

# 18.4 Agent Execution

The selected agent is dispatched through the Agent Execution Engine.

```text
Selected Agent
      │
      ▼
Execution Engine
      │
      ▼
Context Retrieval
      │
      ▼
Agent
      │
      ▼
Tools / LLM
      │
      ▼
Result
```

---

# 18.5 Observation

The Orchestrator receives the result and records:

* Output.
* Evidence.
* Confidence.
* Errors.
* Missing information.
* Recommendations.

---

# 18.6 Evaluation

The Orchestrator evaluates the result against the current objective.

```text
Agent Result
     │
     ▼
Evaluation
     │
 ┌───┼──────────────┐
 ▼   ▼              ▼
Good Partial      Insufficient
```

---

# 18.7 Adaptive Decision

Based on evaluation, the Orchestrator can take several actions.

### Continue

```text
Result Sufficient
      ↓
Next Task
```

### Repeat

```text
Result Incomplete
      ↓
Same Agent
      ↓
New Input / Context
```

### Skip

```text
Task No Longer Required
      ↓
Skip
      ↓
Next Relevant Task
```

### Add Task

```text
New Requirement Discovered
      ↓
Create New Task
      ↓
Execute
```

### Replan

```text
Current Strategy Insufficient
      ↓
Generate New Plan
```

### Finish

```text
Success Criteria Satisfied
      ↓
Complete Workflow
```

---

# 18.8 Agentic Control Loop

The complete control loop is:

```text
                 ┌──────────────────┐
                 │   Research Goal  │
                 └────────┬─────────┘
                          ▼
                    Goal Analysis
                          │
                          ▼
                       Planning
                          │
                          ▼
                   Agent Selection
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
             ┌────────────┼────────────┐
             ▼            ▼            ▼
          Continue      Replan       Finish
             │            │
             │            ▼
             │        New Plan
             │            │
             └────────────┴──────────► Execute
```

This is the central execution architecture of the system.

---

# 18.9 Iterative Execution

An agent may be invoked multiple times during the same workflow.

Example:

```text
Literature Search
       ↓
Paper Analysis
       ↓
Research Gap
       ↓
Evaluation
       ↓
Evidence Insufficient
       ↓
Literature Search AGAIN
       ↓
Paper Analysis AGAIN
       ↓
Research Gap AGAIN
       ↓
Evaluation
       ↓
Goal Satisfied
```

The repeated execution is driven by workflow state and evaluation.

---

# 18.10 Conditional Execution

The Orchestrator may conditionally execute tasks.

Example:

```text
Need Literature Search?
        │
   ┌────┴────┐
   │         │
  Yes        No
   │         │
   ▼         ▼
 Search    Existing
           Context
```

Another example:

```text
Reviewer Result
      │
      ▼
Methodology Issue?
   /          \
 Yes           No
 │              │
 ▼              ▼
Analysis      Continue
```

---

# 18.11 Parallel Execution

Independent tasks may be executed concurrently.

Example:

```text
                     Orchestrator
                          │
            ┌─────────────┼─────────────┐
            ▼             ▼             ▼
        Citation      Conference      Journal
          Agent       Recommendation  Recommendation
            │             │             │
            └─────────────┼─────────────┘
                          ▼
                       Evaluate
```

Parallel execution should only be used when task dependencies permit it.

---

# 18.12 Dependency-Aware Execution

The Orchestration Agent must consider task dependencies.

For example:

```text
Paper Analysis
      │
      ▼
Literature Review
      │
      ▼
Research Gap
```

A Literature Review should not be generated before sufficient paper analysis exists.

However:

```text
Citation Generation
Conference Recommendation
Journal Recommendation
```

may be independent in certain workflows.

---

# 18.13 Goal Completion Evaluation

Goal completion is not determined solely by the number of completed tasks.

Instead:

```text
Completed Tasks
      +
Evidence
      +
Success Criteria
      +
Result Quality
      ↓
Goal Completion Evaluation
```

The Orchestrator should only terminate when the objective has been sufficiently addressed.

---

# 18.14 Example Complete Agentic Workflow

User:

> "Analyze my project and identify research gaps, then help me develop a research direction."

Possible execution:

```text
                    User Goal
                       │
                       ▼
                 Goal Analysis
                       │
                       ▼
                    Planning
                       │
                       ▼
              Inspect Workspace
                       │
                       ▼
              Existing Literature?
                  /         \
                Yes          No
                 │            │
                 ▼            ▼
             Analysis       Search
                 │            │
                 └─────┬──────┘
                       ▼
                Paper Analysis
                       │
                       ▼
               Literature Review
                       │
                       ▼
                Research Gap
                       │
                       ▼
                  Evaluate
                       │
              ┌────────┴────────┐
              ▼                 ▼
          Evidence Good     Evidence Weak
              │                 │
              │                 ▼
              │          Additional Search
              │                 │
              │                 ▼
              │          Additional Analysis
              │                 │
              │                 ▼
              │            Gap Again
              │                 │
              └────────┬────────┘
                       ▼
              Research Direction
                       │
                       ▼
                    Finish
```

This workflow is adaptive because the second research cycle is only introduced if the first cycle does not provide sufficient evidence.

---

# 18.15 Agentic Execution Boundary

The architecture maintains a strict boundary:

```text
┌─────────────────────────────────────┐
│        ORCHESTRATION AGENT          │
│                                     │
│ WHY?                                │
│ WHAT NEXT?                          │
│ WHEN IS IT ENOUGH?                  │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│       SPECIALIZED AI AGENTS         │
│                                     │
│ HOW TO PERFORM THE TASK?            │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│          PLATFORM SERVICES          │
│                                     │
│ WHAT INFORMATION IS AVAILABLE?      │
│ WHAT STATE IS PERSISTED?            │
└─────────────────────────────────────┘
```

This separation is fundamental to the architecture.

---

# 18.16 Why This Is Agentic

The architecture is considered genuinely agentic because the system can:

* Start from a goal.
* Decompose the goal.
* Select tools/agents dynamically.
* Observe intermediate outcomes.
* Evaluate progress.
* Change its plan.
* Repeat tasks.
* Skip tasks.
* Introduce tasks.
* Operate conditionally.
* Execute independent tasks in parallel.
* Decide when the goal is sufficiently satisfied.
* Recover from failures.

The system therefore does not merely execute a predefined chain of prompts.

---

# 19. Data Flow Architecture

The Data Flow Architecture defines how information moves through the system during a research workflow.

The architecture preserves the existing five-layer structure while introducing the **goal → execution → observation → evaluation → replanning** loop.

---

# 19.1 High-Level Data Flow

```text
Researcher
    │
    ▼
Tauri Desktop UI
    │
    ▼
Application Layer
    │
    ▼
Orchestration Agent
    │
    ├──────────────► Project Context Manager
    │                       │
    │                       ▼
    │                Context Package
    │
    ▼
Agent Selection
    │
    ▼
Agent Execution Engine
    │
    ▼
Specialized Agent
    │
    ├──────────────► External Tools / APIs
    │
    ▼
Agent Result
    │
    ▼
Orchestration Agent
    │
    ▼
Evaluation
    │
    ├──────────► Workflow State
    │
    ├──────────► Memory
    │
    └──────────► Context Update
    │
    ▼
Continue / Replan / Finish
```

---

# 19.2 Research Request Flow

When the researcher submits a research request:

```text
User Request
     │
     ▼
Tauri UI
     │
     ▼
Application API
     │
     ▼
Request Validation
     │
     ▼
Orchestration Agent
```

The Application Layer does not determine which agents should execute.

That decision belongs to the Orchestration Agent.

---

# 19.3 Goal Processing Flow

The Orchestration Agent converts the user request into an internal research objective.

```text
User Request
     │
     ▼
Goal Understanding
     │
     ▼
Research Objective
     │
     ▼
Success Criteria
     │
     ▼
Initial Plan
```

Example:

```text
User:
"Find research gaps in federated learning for healthcare."

↓

Goal:
Identify meaningful research gaps.

↓

Success Criteria:
- Relevant literature analyzed
- Methodologies compared
- Limitations identified
- Candidate gaps supported by evidence
- Research direction proposed
```

---

# 19.4 Context Retrieval Flow

Before executing an agent, relevant context is retrieved.

```text
Orchestrator
     │
     ▼
Current Task
     │
     ▼
Context Request
     │
     ▼
Project Context Manager
     │
     ├──────► Workspace
     ├──────► Vector Database
     ├──────► PostgreSQL
     ├──────► Project Memory
     └──────► Workflow State
     │
     ▼
Context Ranking
     │
     ▼
Context Assembly
     │
     ▼
Agent
```

The context package is task-specific.

---

# 19.5 Agent Execution Flow

```text
Selected Agent
      │
      ▼
Agent Execution Engine
      │
      ▼
Input Validation
      │
      ▼
Context Retrieval
      │
      ▼
Prompt Construction
      │
      ▼
LLM / Tools
      │
      ▼
Agent Result
      │
      ▼
Output Validation
      │
      ▼
Orchestrator
```

---

# 19.6 Result Evaluation Flow

The Orchestration Agent evaluates the result.

```text
Agent Result
     │
     ▼
Result Evaluation
     │
     ├── Relevance
     ├── Completeness
     ├── Evidence
     ├── Confidence
     ├── Quality
     └── Goal Progress
     │
     ▼
Decision
```

---

# 19.7 Adaptive Decision Flow

```text
                       Evaluation
                           │
             ┌─────────────┼─────────────┐
             ▼             ▼             ▼
         Sufficient    Insufficient    Failed
             │             │             │
             ▼             ▼             ▼
         Continue       Replan        Recovery
             │             │             │
             ▼             ▼             ▼
        Next Task      New Plan       Retry /
                                          Alternative
```

---

# 19.8 Workflow State Data Flow

Every meaningful workflow transition updates persistent state.

```text
Agent Result
     │
     ▼
Evaluation
     │
     ▼
Workflow State Update
     │
     ├── Current Task
     ├── Completed Tasks
     ├── Pending Tasks
     ├── Evaluation
     ├── Evidence
     ├── Iteration
     └── Status
```

This allows the system to reconstruct the current workflow state at any point.

---

# 19.9 Memory Data Flow

Useful agent results may be stored in project memory.

```text
Agent Result
     │
     ▼
Result Validation
     │
     ▼
Relevant Long-Term Information?
     │
    / \
  Yes  No
  │     │
  ▼     ▼
Memory  Temporary
```

Not every intermediate result needs to become permanent project memory.

---

# 19.10 Context Update Flow

New research knowledge can become available after an agent executes.

Example:

```text
Literature Search
      │
      ▼
New Papers
      │
      ▼
Knowledge Store
      │
      ▼
Context Manager
      │
      ▼
Paper Analysis
```

Thus, the context available to later agents can evolve during execution.

---

# 20. Workflow State Architecture

The Workflow State Architecture provides persistence for autonomous execution.

---

# 20.1 Workflow State Model

A workflow contains:

```text
Workflow
│
├── Identity
│   ├── Workflow ID
│   └── Workspace ID
│
├── Objective
│   ├── Research Goal
│   └── Success Criteria
│
├── Planning
│   ├── Current Plan
│   ├── Current Task
│   ├── Pending Tasks
│   └── Completed Tasks
│
├── Execution
│   ├── Agent Runs
│   ├── Results
│   └── Errors
│
├── Evaluation
│   ├── Evidence
│   ├── Confidence
│   └── Quality
│
└── Status
```

---

# 20.2 Workflow State Lifecycle

```text
CREATED
   │
   ▼
PLANNING
   │
   ▼
RUNNING
   │
   ▼
OBSERVING
   │
   ▼
EVALUATING
   │
   ├───────────────┐
   ▼               ▼
REPLANNING      COMPLETED
   │
   ▼
RUNNING
```

Failure and interruption states:

```text
RUNNING
   │
   ├──► PAUSED
   ├──► CANCELLED
   └──► FAILED
```

---

# 20.3 Workflow State Transition Rules

### CREATED → PLANNING

Triggered when a new research request is accepted.

### PLANNING → RUNNING

Triggered when an executable plan exists.

### RUNNING → OBSERVING

Triggered when an agent produces a result.

### OBSERVING → EVALUATING

Triggered when the result is ready for assessment.

### EVALUATING → RUNNING

Triggered when the current plan remains valid.

### EVALUATING → REPLANNING

Triggered when the current plan is insufficient.

### EVALUATING → COMPLETED

Triggered when success criteria are sufficiently satisfied.

### RUNNING → PAUSED

Triggered by a supported pause operation.

### RUNNING → CANCELLED

Triggered by user cancellation.

### RUNNING → FAILED

Triggered when recovery is not possible.

---

# 20.4 Replanning State

When replanning occurs:

```text
Current Plan
     │
     ▼
Evaluation
     │
     ▼
Plan Insufficient
     │
     ▼
REPLANNING
     │
     ▼
Generate Updated Plan
     │
     ▼
Persist Updated Plan
     │
     ▼
RUNNING
```

The previous plan should remain available for traceability.

---

# 20.5 Iteration Tracking

Each autonomous iteration should have an identifiable iteration number.

Example:

```text
Iteration 1
Search → Analysis → Gap

Evaluation:
Evidence insufficient

Iteration 2
Search → Analysis → Gap

Evaluation:
Evidence sufficient
```

This helps with:

* Debugging
* Monitoring
* Research traceability
* Failure recovery

---

# 21. Agent Communication Architecture

The system uses centralized communication.

Specialized agents do not directly invoke other specialized agents.

---

# 21.1 Communication Pattern

```text
                Orchestration Agent
                  /      |       \
                 /       |        \
                ▼        ▼         ▼
             Agent A   Agent B   Agent C
                │        │         │
                └────────┼─────────┘
                         ▼
                    Orchestrator
```

---

# 21.2 Why Centralized Communication Is Used

Centralized communication provides:

* Consistent workflow control.
* Easier debugging.
* Clear responsibility.
* Centralized logging.
* Easier failure recovery.
* Easier agent replacement.
* Avoidance of circular agent dependencies.

---

# 21.3 Task Request Flow

```text
Orchestrator
     │
     ▼
Agent Execution Engine
     │
     ▼
Specialized Agent
```

The request contains:

* Workflow ID
* Task ID
* Goal
* Objective
* Context
* Constraints
* Expected output

---

# 21.4 Result Flow

```text
Specialized Agent
     │
     ▼
Execution Engine
     │
     ▼
Output Validation
     │
     ▼
Orchestrator
```

The result contains:

* Status
* Result
* Evidence
* Sources
* Confidence
* Missing information
* Recommendations

---

# 21.5 Agent Recommendations

A specialized agent may recommend another action.

For example:

```text
Research Gap Agent

Result:
Potential research gap identified.

Recommendation:
Perform additional literature search.
```

The recommendation is treated as **input to the Orchestrator's decision process**, not as an instruction that automatically triggers another agent.

```text
Agent Recommendation
        │
        ▼
Orchestrator Evaluation
        │
        ▼
Decision
```

---

# 22. End-to-End Sequence Diagrams

The following sequences describe common execution scenarios.

---

# 22.1 Standard Research Workflow

User asks:

> "Identify research gaps in federated learning for healthcare."

```text
User
 │
 │ Research Goal
 ▼
Tauri UI
 │
 ▼
Application Layer
 │
 ▼
Orchestrator
 │
 │ Understand Goal
 │
 │ Define Success Criteria
 │
 │ Create Plan
 ▼
Workflow State Service
 │
 │ Save Plan
 ▼
Orchestrator
 │
 │ Request Context
 ▼
Project Context Manager
 │
 ▼
Orchestrator
 │
 │ Select Literature Search
 ▼
Agent Execution Engine
 │
 ▼
Literature Search Agent
 │
 ▼
Academic APIs
 │
 ▼
Literature Search Result
 │
 ▼
Orchestrator
 │
 │ Evaluate
 ▼
Workflow State
 │
 ▼
Orchestrator
 │
 │ Select Paper Analysis
 ▼
Paper Analysis Agent
 │
 ▼
Orchestrator
 │
 │ Evaluate
 ▼
Literature Review Agent
 │
 ▼
Orchestrator
 │
 │ Evaluate
 ▼
Research Gap Agent
 │
 ▼
Orchestrator
 │
 │ Evaluate Gap
 ▼
Goal Completion Check
 │
 ▼
Final Result
 │
 ▼
Tauri UI
 │
 ▼
User
```

---

# 22.2 Adaptive Research Workflow

This demonstrates the key agentic behavior.

```text
User
 │
 ▼
Orchestrator
 │
 ▼
Plan
 │
 ▼
Literature Search
 │
 ▼
Paper Analysis
 │
 ▼
Research Gap
 │
 ▼
Evaluate
 │
 ▼
Evidence Insufficient
 │
 ▼
REPLAN
 │
 ▼
New Search Strategy
 │
 ▼
Literature Search
 │
 ▼
Additional Paper Analysis
 │
 ▼
Research Gap
 │
 ▼
Evaluate
 │
 ▼
Evidence Sufficient
 │
 ▼
Complete
```

The second research cycle was not predetermined.

It was introduced because the evaluation determined that the first result was insufficient.

---

# 22.3 Reviewer-Driven Iteration

```text
Research Manuscript
       │
       ▼
Academic Writing Agent
       │
       ▼
Draft
       │
       ▼
Reviewer Simulation Agent
       │
       ▼
Review Result
       │
       ▼
Orchestrator Evaluation
       │
       ▼
Methodology Weakness
       │
       ▼
Replan
       │
       ▼
Paper Analysis Agent
       │
       ▼
Academic Writing Agent
       │
       ▼
Reviewer Simulation
       │
       ▼
Evaluation
       │
       ▼
Acceptable
       │
       ▼
Continue
```

---

# 22.4 Parallel Recommendation Workflow

When publication recommendations are independent:

```text
                    Orchestrator
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
      Citation       Conference       Journal
        Agent        Recommendation  Recommendation
          │              │              │
          └──────────────┼──────────────┘
                         ▼
                      Evaluate
                         │
                         ▼
                       Finish
```

---

# 22.5 Failure Recovery Sequence

```text
Orchestrator
     │
     ▼
Literature Search
     │
     X
     │ API Failure
     ▼
Execution Engine
     │
     ▼
Failure Classification
     │
     ▼
Orchestrator
     │
 ┌───┴───────────┐
 ▼               ▼
Retry          Alternative
                 Source
 ▼               ▼
Search ──────────┘
     │
     ▼
Result
     │
     ▼
Continue
```

---

# 22.6 Application Restart Sequence

```text
Workflow Running
      │
      ▼
Application Shutdown
      │
      ▼
Persisted Workflow State
      │
      ▼
Application Restart
      │
      ▼
Load Workflow
      │
      ▼
Validate Last Completed Task
      │
      ▼
Determine Safe Resume Point
      │
      ▼
Resume Execution
```

---

# 23. Architectural Data Ownership

The system follows explicit ownership rules.

| Data                  | Owner                          |
| --------------------- | ------------------------------ |
| User Interface State  | Presentation Layer             |
| Session State         | Application Layer              |
| Research Goal         | Workflow State Service         |
| Workflow Plan         | Workflow State Service         |
| Agent Execution State | Workflow State Service         |
| Project Files         | User Workspace                 |
| Workspace Metadata    | Workspace Services             |
| Paper Metadata        | Knowledge Services             |
| Embeddings            | Vector Database                |
| Project Memory        | Memory Services                |
| Agent Results         | Workflow/Memory Services       |
| Research Reasoning    | AI Layer                       |
| External API Data     | Knowledge/Integration Services |

---

# 23.1 Source of Truth

The architecture defines:

### User Files

**Source of truth:** Local workspace.

### Structured Metadata

**Source of truth:** PostgreSQL.

### Semantic Knowledge

**Source of truth:** Vector Database + associated metadata.

### Workflow State

**Source of truth:** Workflow State Service.

### AI Reasoning

**Source of truth:** Agent execution result, with persisted structured outputs where required.

---

# 24. Architecture Traceability

The updated SAD remains aligned with the previous project documents.

| Requirement               | Architectural Component         |
| ------------------------- | ------------------------------- |
| Research Workspace        | Workspace Services              |
| Project Context           | Project Context Manager         |
| Literature Search         | Literature Search Agent         |
| Paper Analysis            | Paper Analysis Agent            |
| Literature Review         | Literature Review Agent         |
| Research Gap              | Research Gap Agent              |
| Research Outline          | Outline Generation Agent        |
| Academic Writing          | Academic Writing Agent          |
| Citations                 | Citation Agent                  |
| Conference Recommendation | Conference Recommendation Agent |
| Journal Recommendation    | Journal Recommendation Agent    |
| Reviewer Simulation       | Reviewer Simulation Agent       |
| Multi-Agent Orchestration | Orchestration Agent             |
| Adaptive Execution        | Orchestration + Workflow State  |
| Dynamic Replanning        | Orchestration + Workflow State  |
| Persistent Workflow       | Workflow State Service          |
| Semantic Retrieval        | Vector Database                 |
| Project Storage           | Local Workspace                 |
| Desktop Application       | Tauri                           |
| External AI               | LLM Providers                   |
| Academic Search           | Academic APIs                   |

---

# 25. Deployment Architecture

The system uses a **desktop-first deployment architecture based on Tauri**.

The architecture is designed so that the researcher can work directly with a local project folder while the AI and application services provide the intelligence and orchestration required for research tasks.

The deployment architecture does **not** change the five-layer logical architecture.

---

# 25.1 Deployment Overview

```text
┌───────────────────────────────────────────────────────────────┐
│                     USER MACHINE                              │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │              TAURI DESKTOP APPLICATION                  │  │
│  │                                                         │  │
│  │  ┌───────────────────┐   ┌──────────────────────────┐   │  │
│  │  │   React Frontend  │   │     Tauri Runtime        │   │  │
│  │  │                   │   │                          │   │  │
│  │  │ UI / Dashboard    │   │ File System Access       │   │  │
│  │  │ Workspace Explorer│   │ Desktop Integration      │   │  │
│  │  │ Chat Interface    │   │ Native APIs              │   │  │
│  │  └───────────────────┘   └────────────┬─────────────┘   │  │
│  │                                       │                 │  │
│  │                                       ▼                 │  │
│  │                              Local Workspace            │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                │
└──────────────────────────────┼────────────────────────────────┘
                               │
                               │ API / Service Communication
                               ▼
┌───────────────────────────────────────────────────────────────┐
│                    APPLICATION / AI SERVICES                  │
│                                                               │
│  FastAPI                                                      │
│  Orchestration Agent                                          │
│  Specialized Agents                                           │
│  Project Context Manager                                      │
│  Workflow State Services                                      │
└───────────────────────────────┬───────────────────────────────┘
                                │
             ┌──────────────────┼──────────────────┐
             ▼                  ▼                  ▼
       PostgreSQL          Vector Database      LLM APIs
                                                    │
                                                    ▼
                                             Academic APIs
```

---

# 25.2 Desktop Application

The desktop application is built using:

* **Tauri**
* **React**
* **TypeScript**

Tauri provides the native desktop runtime while React provides the user interface.

---

# 25.3 Why Tauri

Tauri is selected because the system needs controlled access to the user's local research workspace.

The researcher may select an existing project folder containing:

* Research papers
* Notes
* Source code
* Datasets
* Documents
* Research drafts

The application can then build project context from these resources.

This provides a major advantage over a purely web-based architecture for this particular project.

---

# 25.4 Tauri Runtime Responsibilities

The Tauri runtime is responsible for desktop-specific capabilities such as:

* Opening project folders.
* Reading authorized files.
* Monitoring workspace changes.
* Providing native filesystem access.
* Managing desktop application lifecycle.
* Communicating with the frontend.
* Enforcing application-level permissions.

Tauri does **not** perform AI reasoning.

---

# 25.5 React Frontend Responsibilities

The React frontend is responsible for:

* Workspace interface.
* Research chat.
* Agent execution status.
* Research results.
* Document viewing.
* Workflow progress.
* User controls.
* Error messages.
* Generated artifacts.

The frontend should not contain the core AI orchestration logic.

---

# 25.6 Backend / Application Services

The backend services provide the application and AI infrastructure.

The architecture uses **FastAPI** for the application/API layer.

Responsibilities include:

* API endpoints.
* Authentication.
* Request validation.
* Session management.
* AI orchestration integration.
* Agent execution.
* Context management.
* Workflow state management.

---

# 25.7 Service Deployment

For the student project, the backend and supporting infrastructure can be deployed locally or on a controlled development server.

A practical deployment configuration is:

```text id="jflj8m"
                    User Machine
                         │
                  ┌──────┴──────┐
                  ▼             ▼
              Tauri UI       Local Project
                  │
                  ▼
              FastAPI
                  │
        ┌─────────┼─────────┐
        ▼         ▼         ▼
   PostgreSQL   Vector DB   AI APIs
```

The architecture should remain capable of being moved to cloud infrastructure later.

---

# 25.8 Local Development Deployment

During development:

```text id="9p0m2r"
┌───────────────────────────────┐
│ Developer Machine             │
│                               │
│ Tauri Application             │
│ FastAPI                       │
│ PostgreSQL                    │
│ Vector Database               │
│                               │
│ Project Workspace             │
└───────────────┬───────────────┘
                │
                ▼
         External AI APIs
```

This is sufficient for the student project.

---

# 25.9 Future Cloud Deployment

The architecture does not require redesign for future cloud deployment.

The deployment could later become:

```text id="3az2qp"
Tauri Desktop
      │
      ▼
Cloud API
      │
 ┌────┼───────────┐
 ▼    ▼           ▼
AI   Platform   Database
      │
      ▼
External APIs
```

The five-layer logical architecture remains unchanged.

---

# 26. Security Architecture

Security is especially important because the application can access local research workspaces.

The security architecture therefore follows:

> **User-authorized workspace access + controlled AI context access + protected service communication.**

---

# 26.1 Security Boundaries

The major security boundaries are:

```text id="l0uy7t"
User
 │
 ▼
Tauri Application
 │
 │ Authorization Boundary
 ▼
Application Services
 │
 │ AI Access Boundary
 ▼
Project Context Manager
 │
 ▼
Authorized Context
 │
 ▼
AI Agents
```

Agents should not receive unrestricted access to the user's filesystem.

---

# 26.2 Workspace Isolation

Each workspace should be logically isolated.

For example:

```text id="v9v10z"
Workspace A
   │
   ├── Files
   ├── Metadata
   ├── Embeddings
   ├── Memory
   └── Workflow State

Workspace B
   │
   ├── Files
   ├── Metadata
   ├── Embeddings
   ├── Memory
   └── Workflow State
```

Information from Workspace A should not automatically appear in Workspace B.

---

# 26.3 File Access Control

The system should only access files within a workspace explicitly selected or authorized by the researcher.

The flow is:

```text id="e9f1p7"
User Selects Folder
       │
       ▼
Tauri Permission
       │
       ▼
Workspace Service
       │
       ▼
Authorized Workspace
```

---

# 26.4 Agent Filesystem Isolation

AI agents should not have direct unrestricted filesystem access.

Instead:

```text id="j5y5cg"
AI Agent
   │
   ▼
Context Request
   │
   ▼
Project Context Manager
   │
   ▼
Workspace Service
   │
   ▼
Authorized Resource
```

This is an important security boundary.

---

# 26.5 API Security

Communication between the desktop application and backend services should use protected communication channels.

Security mechanisms include:

* Authentication.
* Authorization.
* Secure API credentials.
* Request validation.
* Protected endpoints.

---

# 26.6 LLM API Key Protection

LLM provider credentials should not be exposed directly to the React frontend.

Instead:

```text id="t3d9xq"
React
  │
  ▼
FastAPI
  │
  ▼
LLM Service
  │
  ▼
LLM Provider
```

API credentials should be handled by the appropriate service layer.

---

# 26.7 Sensitive Project Data

Research projects may contain:

* Unpublished research.
* Source code.
* Proprietary datasets.
* Personal information.
* Confidential documents.

The system should therefore minimize unnecessary transmission of project data to external AI services.

Only relevant context should be sent.

---

# 26.8 Data Minimization

The Context Manager should follow:

> **Retrieve only what is necessary for the current task.**

For example, if the agent needs three paragraphs from a paper, the entire workspace should not be transmitted to the LLM.

---

# 26.9 External API Boundary

External services receive only information required for their operation.

```text id="1s7d43"
Internal System
      │
      ▼
Integration Service
      │
      ▼
Filtered Request
      │
      ▼
External API
```

---

# 27. Scalability Architecture

Although this is a student project, the architecture should remain scalable enough to support future expansion.

---

# 27.1 Horizontal Scalability

The application services can later be scaled independently.

```text id="r2h7v5"
                  API Gateway
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
       Backend 1   Backend 2   Backend 3
          │           │           │
          └───────────┼───────────┘
                      ▼
                   Database
```

---

# 27.2 Agent Scalability

Specialized agents are modular.

Future agents can be added without changing the existing agents.

Example:

```text id="6zyb7d"
Current Agents
     │
     ├── Search
     ├── Analysis
     ├── Review
     └── Gap

Future
     ├── Dataset Analysis
     ├── Statistical Analysis
     └── Research Ethics
```

The Orchestration Agent can discover registered capabilities through the Agent Registry.

---

# 27.3 Parallel Agent Execution

Independent tasks can be executed concurrently.

```text id="l0z9hr"
Orchestrator
     │
     ├──────► Agent A
     │
     ├──────► Agent B
     │
     └──────► Agent C
                 │
                 ▼
              Results
                 │
                 ▼
             Evaluation
```

Parallel execution should only occur where dependencies permit it.

---

# 27.4 Context Scalability

Large research workspaces should not be loaded entirely into the LLM context.

Instead:

```text id="c4g4n4"
Large Workspace
      │
      ▼
Index
      │
      ▼
Semantic Retrieval
      │
      ▼
Relevant Chunks
      │
      ▼
LLM Context
```

This allows the system to work with projects much larger than a single LLM context window.

---

# 27.5 Storage Scalability

Structured data and semantic data are stored separately.

```text id="mndp5b"
Research Data
    │
    ├── Structured ──► PostgreSQL
    │
    └── Semantic ───► Vector Database
```

This allows each storage system to be optimized for its intended workload.

---

# 28. Fault Tolerance Architecture

The system must isolate failures whenever possible.

---

# 28.1 Agent Failure Isolation

If one agent fails:

```text id="zj8o1w"
Agent A ──► Success
Agent B ──► Failure
Agent C ──► Not Yet Executed
             │
             ▼
        Orchestrator
             │
        ┌────┴────┐
        ▼         ▼
      Retry    Replan
```

The entire workflow should not automatically crash.

---

# 28.2 External API Failure

If an external service fails:

```text id="z2d5pw"
External API
     │
     X
     │
     ▼
Integration Service
     │
     ▼
Failure Classification
     │
     ▼
Orchestrator
     │
 ┌───┴────────┐
 ▼            ▼
Retry       Alternative
              Source
```

---

# 28.3 LLM Failure

LLM failures may include:

* Timeout.
* Rate limit.
* Invalid response.
* Service unavailable.

The system should:

1. Detect the failure.
2. Classify it.
3. Retry where appropriate.
4. Change strategy where possible.
5. Preserve workflow state.
6. Return a controlled error if recovery fails.

---

# 28.4 Workflow Recovery

Persistent workflow state enables recovery.

```text id="8adw41"
Workflow
   │
   ▼
Failure
   │
   ▼
Persist State
   │
   ▼
Recovery Strategy
   │
   ├── Retry
   ├── Alternative
   ├── Replan
   └── User Intervention
```

---

# 28.5 Partial Results

If complete execution is impossible, the system should return useful partial results where appropriate.

Example:

```text id="x0a5m6"
Completed:
✓ Literature Search
✓ Paper Analysis

Failed:
✗ Literature Review

Available:
Paper metadata
Paper summaries
Analysis results
```

The researcher should not lose successful work simply because a later stage failed.

---

# 29. Logging and Monitoring Architecture

The system requires observability for both traditional application operations and autonomous AI execution.

---

# 29.1 Logging Layers

```text id="b0q7ce"
Application Logs
      │
AI Agent Logs
      │
Workflow Logs
      │
Platform Logs
      │
Integration Logs
```

---

# 29.2 Agent Execution Logging

Each agent execution should record information such as:

```text id="s8nq7f"
Workflow ID
Task ID
Agent ID
Start Time
End Time
Status
Execution Duration
Tool Usage
Result Status
Error Information
Iteration Number
```

Sensitive content should not be unnecessarily logged.

---

# 29.3 Workflow Logging

The system should record major workflow transitions.

Example:

```text id="7j3w4a"
10:00  Workflow Created
10:01  Planning Started
10:02  Literature Search Started
10:05  Literature Search Completed
10:06  Paper Analysis Started
10:10  Research Gap Completed
10:11  Evaluation: Evidence Insufficient
10:12  Replanning Started
10:13  New Search Started
```

This makes autonomous behavior traceable.

---

# 29.4 Decision Trace

The system should maintain a structured record of important workflow decisions.

For example:

```text id="x8q1o0"
Decision:
Perform additional literature search.

Reason:
Current evidence insufficient to support candidate research gap.

Based On:
Research Gap Agent result
Evaluation result
Success criteria
```

This is not intended to expose hidden chain-of-thought reasoning.

It is a **high-level operational decision trace** describing what action was taken and why at the system level.

---

# 29.5 Monitoring Metrics

Useful metrics include:

* Workflow completion rate.
* Average workflow duration.
* Agent execution time.
* Agent failure rate.
* Retry count.
* Replanning frequency.
* LLM API usage.
* Academic API usage.
* Context retrieval latency.
* Indexing latency.
* Token consumption.
* Workflow completion success.

---

# 29.6 Performance Monitoring

The architecture should track:

```text id="07z8n3"
Request
   │
   ├── API Latency
   ├── Context Retrieval Latency
   ├── Agent Execution Time
   ├── Tool Latency
   ├── Evaluation Time
   └── Total Workflow Time
```

This allows bottlenecks to be identified.

---

# 30. Architectural Design Decisions

The following decisions are now considered **locked** for this project.

---

## AD-01 — Desktop-First Application

**Decision:** Use Tauri for the desktop application.

**Reason:** The system needs controlled access to local research project folders.

---

## AD-02 — React Frontend

**Decision:** Use React + TypeScript.

**Reason:** Provides a modular desktop user interface through Tauri.

---

## AD-03 — Five-Layer Architecture

**Decision:** Maintain exactly five architectural layers.

```text id="3qj8pq"
Presentation
Application
AI
Platform
External Services
```

**Reason:** Provides clear separation of concerns without unnecessary architectural complexity.

---

## AD-04 — Centralized Orchestration

**Decision:** Use one Orchestration Agent.

**Reason:** Centralized workflow control prevents conflicting agent-level planning.

---

## AD-05 — Specialized AI Agents

**Decision:** Maintain 10 specialized agents plus 1 Orchestration Agent.

**Reason:** Provides modular domain-specific capabilities.

---

## AD-06 — Adaptive Agentic Execution

**Decision:** Workflows are goal-driven and dynamically adaptable.

**Reason:** A fixed linear pipeline would not provide sufficient autonomy.

---

## AD-07 — Persistent Workflow State

**Decision:** Store workflow state in the Platform Layer.

**Reason:** Enables iterative execution, recovery, replanning, and application restart.

---

## AD-08 — Centralized Context Management

**Decision:** Project Context Manager is the gateway to project information.

**Reason:** Prevents unrestricted agent filesystem access and reduces unnecessary context.

---

## AD-09 — Local Project Workspace

**Decision:** User's existing project folder is the primary workspace.

**Reason:** Allows the AI system to understand the complete research project rather than isolated uploaded documents.

---

## AD-10 — Vector Retrieval

**Decision:** Use semantic retrieval for large project contexts.

**Reason:** LLMs cannot efficiently consume entire research workspaces.

---

## AD-11 — Specialized Storage

**Decision:** Use PostgreSQL for structured information and a Vector Database for semantic information.

**Reason:** Each storage mechanism is optimized for its purpose.

---

## AD-12 — Centralized Agent Communication

**Decision:** Specialized agents communicate through the Orchestration Agent.

**Reason:** Simplifies coordination and prevents uncontrolled agent-to-agent dependencies.

---

## AD-13 — Controlled Autonomy

**Decision:** Agents operate autonomously within defined limits.

**Reason:** Researcher control and system reliability must be maintained.

---

## AD-14 — Human Oversight

**Decision:** The researcher remains responsible for final academic decisions.

**Reason:** AI-generated research content requires human verification.

---

# 31. Frozen Architecture Baseline

At this point, the system architecture should be considered **locked**.

The final structural architecture is:

```text id="9b3t1v"
                 ┌───────────────────────┐
                 │   PRESENTATION        │
                 │   Tauri + React       │
                 └───────────┬───────────┘
                             │
                             ▼
                 ┌───────────────────────┐
                 │   APPLICATION         │
                 │   FastAPI / API       │
                 └───────────┬───────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────┐
│                         AI LAYER                          │
│                                                           │
│                  Orchestration Agent                      │
│                          │                                │
│            ┌─────────────┴─────────────┐                  │
│            ▼                           ▼                  │
│       Knowledge Agents          Writing & Publication     │
│                                  Agents                   │
└────────────────────────────┬──────────────────────────────┘
                             │
                             ▼
                 ┌───────────────────────┐
                 │   PLATFORM            │
                 │                       │
                 │ Context Manager       │
                 │ Workspace Services    │
                 │ Knowledge Services    │
                 │ Memory Services       │
                 │ Workflow State        │
                 │ Storage Services      │
                 └───────────┬───────────┘
                             │
                             ▼
                 ┌───────────────────────┐
                 │ EXTERNAL SERVICES     │
                 │                       │
                 │ LLM Providers         │
                 │ Academic APIs         │
                 └───────────────────────┘
```

---

# 31.1 Frozen Agentic Control Architecture

Inside the AI Layer, the execution model is permanently defined as:

```text id="f7xg54"
                    RESEARCH GOAL
                         │
                         ▼
                   ORCHESTRATOR
                         │
                         ▼
                      PLAN
                         │
                         ▼
                  SELECT AGENT
                         │
                         ▼
                     EXECUTE
                         │
                         ▼
                     OBSERVE
                         │
                         ▼
                    EVALUATE
                         │
              ┌──────────┼──────────┐
              ▼          ▼          ▼
           CONTINUE    REPLAN     FINISH
              │          │
              │          ▼
              │       NEW PLAN
              │          │
              └──────────┴──────► EXECUTE
```

This is the **agentic behavior model**, not a new architectural layer.

---

# 31.2 What Is Now Frozen

The following will **not be changed in later documents unless there is a formal architecture revision**:

### Architecture

* Five-layer architecture.
* Tauri desktop application.
* React + TypeScript frontend.
* FastAPI application layer.
* Centralized Orchestration Agent.
* Knowledge Agent Layer.
* Writing & Publication Agent Layer.
* Platform Layer.
* External Services Layer.

### Core Platform Components

* Project Context Manager.
* Workspace Services.
* Knowledge Services.
* Memory Services.
* Workflow State Services.
* Storage Services.

### AI Execution Model

* Goal-driven.
* Dynamic agent selection.
* Observation.
* Evaluation.
* Conditional execution.
* Iterative execution.
* Replanning.
* Parallel execution where appropriate.
* Goal-completion evaluation.

### Agent Communication

* Centralized through the Orchestration Agent.
* No uncontrolled direct agent-to-agent workflow control.

---

# 31.3 What Can Still Change

Freezing the architecture does **not** prevent implementation decisions from evolving.

The following may still be refined during TDD and implementation:

* Exact database schema.
* API endpoint names.
* Python package choices.
* React component structure.
* Prompt templates.
* LLM provider.
* Embedding model.
* Vector database implementation.
* Error codes.
* UI design.
* Logging implementation.
* Agent implementation details.
* Test strategy.

These changes do not constitute architectural changes as long as they remain within the frozen architecture.

---

# 32. Architecture Compliance Checklist

This section provides the final compliance checklist for the **frozen architecture**.

The purpose is to verify that the implementation remains consistent with the decisions made in the PRD, FSD, and AAS.

---

## 32.1 Structural Architecture

| Requirement                                       | Status |
| ------------------------------------------------- | ------ |
| Five-layer architecture is maintained             | ✅      |
| Presentation Layer exists                         | ✅      |
| Application Layer exists                          | ✅      |
| AI Layer exists                                   | ✅      |
| Platform Layer exists                             | ✅      |
| External Services Layer exists                    | ✅      |
| No additional architectural layer introduced      | ✅      |
| Tauri remains the desktop framework               | ✅      |
| React + TypeScript remains the frontend           | ✅      |
| FastAPI remains the application/backend framework | ✅      |

---

# 32.2 AI Architecture

| Requirement                                    | Status |
| ---------------------------------------------- | ------ |
| Centralized Orchestration Agent                | ✅      |
| Knowledge Agent Layer                          | ✅      |
| Writing & Publication Agent Layer              | ✅      |
| 11 total agents                                | ✅      |
| Specialized agents remain task-focused         | ✅      |
| Specialized agents do not control the workflow | ✅      |
| Agent Registry                                 | ✅      |
| Agent Execution Engine                         | ✅      |
| Standardized agent interface                   | ✅      |
| Agent output validation                        | ✅      |

---

# 32.3 Agentic Execution

| Requirement                          | Status |
| ------------------------------------ | ------ |
| Goal-driven execution                | ✅      |
| Initial planning                     | ✅      |
| Dynamic agent selection              | ✅      |
| Context-aware execution              | ✅      |
| Intermediate observation             | ✅      |
| Result evaluation                    | ✅      |
| Conditional execution                | ✅      |
| Iterative execution                  | ✅      |
| Dynamic replanning                   | ✅      |
| Task skipping                        | ✅      |
| Task addition                        | ✅      |
| Parallel execution where appropriate | ✅      |
| Goal-completion evaluation           | ✅      |
| Failure recovery                     | ✅      |
| User intervention                    | ✅      |

The resulting workflow is:

```text id="z6k4s3"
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
┌───────────┬───────────┬───────────┐
│           │           │
Continue   Replan      Finish
│           │
▼           ▼
Next      New Plan
Task        │
            ▼
         Execute
```

---

# 32.4 Platform Architecture

| Requirement                 | Status |
| --------------------------- | ------ |
| Project Context Manager     | ✅      |
| Workspace Services          | ✅      |
| Knowledge Services          | ✅      |
| Memory Services             | ✅      |
| Workflow State Services     | ✅      |
| Storage Services            | ✅      |
| Controlled workspace access | ✅      |
| Context isolation           | ✅      |
| Incremental indexing        | ✅      |
| Semantic retrieval          | ✅      |
| Persistent workflow state   | ✅      |
| Workspace recovery          | ✅      |

---

# 32.5 Storage Architecture

| Data                     | Storage         |
| ------------------------ | --------------- |
| User/project metadata    | PostgreSQL      |
| Workflow state           | PostgreSQL      |
| Agent execution metadata | PostgreSQL      |
| Research metadata        | PostgreSQL      |
| Document embeddings      | Vector Database |
| Semantic chunks          | Vector Database |
| Original project files   | Local Workspace |

This separation remains part of the architecture baseline.

---

# 32.6 Security Architecture

| Requirement                        | Status |
| ---------------------------------- | ------ |
| Workspace isolation                | ✅      |
| Authorized filesystem access       | ✅      |
| AI filesystem isolation            | ✅      |
| Protected API communication        | ✅      |
| API credential protection          | ✅      |
| Context minimization               | ✅      |
| External API boundary              | ✅      |
| User control over workspace access | ✅      |

---

# 32.7 Reliability Architecture

| Requirement                    | Status |
| ------------------------------ | ------ |
| Agent failure isolation        | ✅      |
| API failure handling           | ✅      |
| LLM failure handling           | ✅      |
| Retry mechanism                | ✅      |
| Alternative execution strategy | ✅      |
| Workflow state persistence     | ✅      |
| Partial result preservation    | ✅      |
| Application restart recovery   | ✅      |
| User cancellation              | ✅      |

---

# 33. Technology Mapping

The architecture maps to the following implementation technologies.

| Architectural Area  | Proposed Technology                            |
| ------------------- | ---------------------------------------------- |
| Desktop Framework   | Tauri                                          |
| Frontend            | React                                          |
| Frontend Language   | TypeScript                                     |
| Backend/API         | FastAPI                                        |
| Backend Language    | Python                                         |
| Structured Database | PostgreSQL                                     |
| Vector Database     | Vector DB implementation                       |
| Document Parsing    | Python document/PDF parsers                    |
| Embeddings          | Embedding API/model                            |
| LLM                 | LLM API                                        |
| Academic Search     | Semantic Scholar / CrossRef / arXiv / OpenAlex |
| Local Filesystem    | Tauri filesystem APIs                          |

The exact library choices can be finalized during TDD.

---

# 33.1 Technology Abstraction

The architecture should not tightly couple the AI system to a single LLM provider.

Conceptually:

```text id="7y91kx"
                 AI Layer
                    │
                    ▼
              LLM Interface
                    │
       ┌────────────┼────────────┐
       ▼            ▼            ▼
    Provider A   Provider B   Local Model
```

This allows the project to change models without changing the agent architecture.

---

# 33.2 Academic API Abstraction

Similarly, academic retrieval should be abstracted.

```text id="y6h0lq"
Literature Search Agent
          │
          ▼
Academic Search Interface
          │
     ┌────┼────┬────┐
     ▼    ▼    ▼    ▼
Semantic CrossRef arXiv OpenAlex
Scholar
```

The agent should not contain provider-specific logic wherever avoidable.

---

# 34. Architecture Traceability Matrix

The following matrix connects the major requirements to their architectural implementation.

| Requirement               | PRD            | FSD                       | AAS                     | SAD Component                 |
| ------------------------- | -------------- | ------------------------- | ----------------------- | ----------------------------- |
| Research Workspace        | FR-01          | Workspace Management      | Context Access          | Workspace Services            |
| Resource Import           | FR-02          | Workspace Import          | Context Access          | Workspace Services            |
| File Indexing             | FR-03          | Indexing                  | Context Retrieval       | Indexing Architecture         |
| Literature Search         | FR-04          | Literature Search         | Literature Search Agent | Knowledge Layer               |
| Paper Analysis            | FR-05          | Paper Analysis            | Paper Analysis Agent    | Knowledge Layer               |
| Literature Review         | FR-06          | Literature Review         | Literature Review Agent | Knowledge Layer               |
| Research Gaps             | FR-07          | Gap Identification        | Research Gap Agent      | Knowledge Layer               |
| Research Outline          | FR-08          | Outline Generation        | Outline Agent           | Writing Layer                 |
| Academic Writing          | FR-09          | Writing Assistance        | Writing Agent           | Writing Layer                 |
| Citation                  | FR-10          | Citation Management       | Citation Agent          | Writing Layer                 |
| Conference Recommendation | FR-11          | Conference Recommendation | Conference Agent        | Publication Layer             |
| Journal Recommendation    | FR-12          | Journal Recommendation    | Journal Agent           | Publication Layer             |
| Reviewer Simulation       | FR-13          | Reviewer Simulation       | Reviewer Agent          | Publication Layer             |
| Multi-Agent Orchestration | Deliverable    | Orchestration             | Orchestration Agent     | Coordinator Layer             |
| Adaptive Execution        | Agentic Update | Adaptive Workflow         | Orchestration           | Agentic Control Loop          |
| Replanning                | Agentic Update | Replanning                | Orchestration           | Workflow State + Orchestrator |
| Project Context           | FR-03          | Context Manager           | Context Access          | Project Context Manager       |
| Workflow Persistence      | Agentic Update | Workflow State            | Workflow Memory         | Workflow State Service        |

---

# 35. Architecture-to-Agent Mapping

The final agent architecture is:

```text id="7u5hpx"
                         AI LAYER
                            │
                            ▼
                 ┌─────────────────────┐
                 │ ORCHESTRATION AGENT │
                 └──────────┬──────────┘
                            │
              ┌─────────────┴─────────────┐
              │                           │
              ▼                           ▼
      KNOWLEDGE LAYER             WRITING & PUBLICATION
              │                           │
     ┌────────┼────────┐         ┌────────┼────────┐
     ▼        ▼        ▼         ▼        ▼        ▼
  Search   Analysis  Review    Outline  Writing  Citation
     │
     ▼
   Gap                         Conference
                                Journal
                                Reviewer
```

Total:

**1 Orchestration Agent + 10 Specialized Agents = 11 Agents**

---

# 35.1 Agent Responsibility Boundary

The architecture maintains this distinction:

```text id="o0qfqb"
Orchestration Agent
       │
       │ "What should happen next?"
       ▼
Specialized Agent
       │
       │ "How should this task be performed?"
       ▼
Platform
       │
       │ "What information and resources are available?"
       ▼
External Services
       │
       │ "Provide models / academic data"
```

This separation is one of the most important design decisions in the system.

---

# 36. Final Architecture Diagram

The complete frozen architecture can now be represented as:

```text id="f0y4pp"
┌──────────────────────────────────────────────────────────────────┐
│                         USER / RESEARCHER                       │
└──────────────────────────────┬───────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER                           │
│                                                                  │
│                 Tauri + React + TypeScript                       │
│                                                                  │
│ Workspace │ Chat │ Documents │ Results │ Workflow Status         │
└──────────────────────────────┬───────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────┐
│                      APPLICATION LAYER                           │
│                                                                  │
│ API Gateway │ Authentication │ Sessions │ Validation │ Routing   │
└──────────────────────────────┬───────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────┐
│                           AI LAYER                               │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                COORDINATOR LAYER                           │  │
│  │                                                            │  │
│  │              ORCHESTRATION AGENT                           │  │
│  │                                                            │  │
│  │ Goal → Plan → Select → Execute → Observe → Evaluate        │  │
│  │                    ↓                                       │  │
│  │              Continue / Replan / Finish                    │  │
│  └───────────────────────────┬────────────────────────────────┘  │
│                              │                                   │
│             ┌────────────────┴────────────────┐                  │
│             ▼                                 ▼                  │
│  ┌────────────────────────┐      ┌────────────────────────────┐  │
│  │   KNOWLEDGE LAYER      │      │ WRITING & PUBLICATION      │  │
│  │                        │      │                            │  │
│  │ Literature Search      │      │ Outline Generation         │  │
│  │ Paper Analysis         │      │ Academic Writing           │  │
│  │ Literature Review      │      │ Citation                   │  │
│  │ Research Gap           │      │ Conference Recommendation  │  │
│  │                        │      │ Journal Recommendation     │  │
│  │                        │      │ Reviewer Simulation        │  │
│  └────────────────────────┘      └────────────────────────────┘  │
└──────────────────────────────┬───────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────┐
│                       PLATFORM LAYER                             │
│                                                                  │
│ Project Context Manager                                          │
│                                                                  │
│ Workspace Services │ Knowledge Services │ Memory Services        │
│                                                                  │
│ Workflow State Services │ Storage Services                       │
│                                                                  │
│ ┌──────────────────────────────────────────────────────────────┐ │
│ │                    STORAGE                                   │ │
│ │ PostgreSQL │ Vector Database │ Local Workspace               │ │
│ └──────────────────────────────────────────────────────────────┘ │
└──────────────────────────────┬───────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────┐
│                    EXTERNAL SERVICES                             │
│                                                                  │
│ LLM Providers │ Academic APIs │ Embedding Services               │
│                                                                  │
│ Semantic Scholar │ CrossRef │ arXiv │ OpenAlex                   │
└──────────────────────────────────────────────────────────────────┘
```

---

# 37. Final Agentic Architecture

The most important part of the architecture is the control loop inside the AI Layer.

```text id="k0q9q8"
                         USER GOAL
                            │
                            ▼
                  ┌─────────────────────┐
                  │ ORCHESTRATION AGENT │
                  └──────────┬──────────┘
                             │
                             ▼
                          PLAN
                             │
                             ▼
                     AGENT SELECTION
                             │
                             ▼
                          CONTEXT
                             │
                             ▼
                         EXECUTION
                             │
                             ▼
                        AGENT RESULT
                             │
                             ▼
                         OBSERVATION
                             │
                             ▼
                         EVALUATION
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
          CONTINUE         REPLAN         FINISH
              │              │
              │              ▼
              │          UPDATED PLAN
              │              │
              └──────────────┴─────────────►
                             EXECUTION
```

This control loop is what differentiates the system from a simple linear multi-agent pipeline.

---

# 38. Architecture Invariants

The following invariants must remain true throughout implementation.

### Invariant 1

**Only the Orchestration Agent controls the workflow.**

---

### Invariant 2

**Specialized agents perform tasks but do not control the overall workflow.**

---

### Invariant 3

**AI agents do not have unrestricted direct filesystem access.**

---

### Invariant 4

**Project context is provided through the Project Context Manager.**

---

### Invariant 5

**Persistent workflow state belongs to the Platform Layer.**

---

### Invariant 6

**The research goal is more important than any predefined workflow sequence.**

---

### Invariant 7

**The system may change its execution plan based on intermediate results.**

---

### Invariant 8

**The researcher retains control over final academic content and decisions.**

---

### Invariant 9

**The five-layer architecture remains unchanged.**

---

### Invariant 10

**New agents must integrate through the existing Agent Registry and Orchestration architecture.**

---

# 39. Final Architecture Summary

The Agentic AI Research Assistant uses a **five-layer, desktop-first, centralized multi-agent architecture**.

The architecture consists of:

### Presentation

**Tauri + React + TypeScript**

Provides the researcher-facing desktop experience and controlled access to the local research workspace.

### Application

**FastAPI**

Provides API, authentication, validation, routing, and application services.

### AI

Contains:

* 1 Orchestration Agent
* 4 Knowledge Agents
* 6 Writing & Publication Agents

The AI Layer provides goal-driven, adaptive research execution.

### Platform

Provides:

* Project Context Manager
* Workspace Services
* Knowledge Services
* Memory Services
* Workflow State Services
* Storage Services

### External Services

Provides:

* LLM inference
* Academic literature
* Embeddings
* External research APIs

---

# 39.1 Final Execution Model

The complete system follows:

```text id="0tq1sp"
Researcher
    │
    ▼
Research Goal
    │
    ▼
Orchestration Agent
    │
    ▼
Initial Plan
    │
    ▼
Dynamic Agent Selection
    │
    ▼
Context Retrieval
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
    ├──────────────┐
    ▼              ▼
Continue         Replan
    │              │
    │              ▼
    │          New Plan
    │              │
    └──────────────┘
           │
           ▼
      Goal Evaluation
           │
      ┌────┴────┐
      ▼         ▼
   Complete   Continue
      │
      ▼
Final Research Output
      │
      ▼
Researcher Review
```

---

# 40. SAD Final Status

| Area                           | Status        |
| ------------------------------ | ------------- |
| Five-Layer Architecture        | 🔒 **LOCKED** |
| Tauri Desktop Architecture     | 🔒 **LOCKED** |
| Application Architecture       | 🔒 **LOCKED** |
| AI Layer Architecture          | 🔒 **LOCKED** |
| Platform Layer Architecture    | 🔒 **LOCKED** |
| External Services Architecture | 🔒 **LOCKED** |
| 11-Agent Architecture          | 🔒 **LOCKED** |
| Centralized Orchestration      | 🔒 **LOCKED** |
| Project Context Manager        | 🔒 **LOCKED** |
| Workflow State Service         | 🔒 **LOCKED** |
| Goal-Driven Execution          | 🔒 **LOCKED** |
| Dynamic Agent Selection        | 🔒 **LOCKED** |
| Observation & Evaluation       | 🔒 **LOCKED** |
| Dynamic Replanning             | 🔒 **LOCKED** |
| Iterative Execution            | 🔒 **LOCKED** |
| Conditional Execution          | 🔒 **LOCKED** |
| Parallel Execution             | 🔒 **LOCKED** |
| Failure Recovery               | 🔒 **LOCKED** |
| Human Oversight                | 🔒 **LOCKED** |

---

# SAD v2.0 — COMPLETE

The **System Architecture Document is now complete**.