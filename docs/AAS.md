# Agentic AI Research Assistant: A Multi-Agent Platform for Intelligent Research Writing and Publication Support

| Document Information | Details                                                                                                        |
| -------------------- | -------------------------------------------------------------------------------------------------------------- |
| **Project Name**     | Agentic AI Research Assistant: A Multi-Agent Platform for Intelligent Research Writing and Publication Support |
| **Document Type**    | AI Agent Specification (AAS)                                                                                   |
| **Version**          | 2.1                                                                                                            |
| **Status**           | Draft                                                                                                          |
| **Prepared By**      | Team E-05                                                                                                      |
| **Architecture**     | Five-Layer Enterprise Architecture                                                                             |
| **AI Framework**     | Multi-Agent Agentic AI                                                                                         |

---

# Table of Contents

1. Purpose
2. Scope
3. Relationship with System Architecture
4. AI Layer Overview
5. Layered AI Architecture
6. AI Communication Model
7. Common Agent Interface
8. Common Agent Execution Lifecycle
9. Coordinator Layer
10. Knowledge Layer
11. Writing & Publication Layer
12. Context Access Model
13. Shared Memory Architecture
14. Agent Communication Protocol
15. Failure Recovery
16. Agent Execution Lifecycle
17. Overall Agent Capability Matrix
18. AI Layer Design Principles
19. Future Extensibility
20. Document Summary

---

# 1. Purpose

The AI Agent Specification (AAS) defines the behavior, responsibilities, capabilities, reasoning strategies, communication protocols, context access mechanisms, memory usage, tools, constraints, and failure handling of every AI agent within the Agentic AI Research Assistant.

The purpose of this document is to establish a standardized design for all intelligent agents participating in the research workflow, ensuring that every agent operates consistently while remaining independent, modular, reusable, and scalable.

In Version 2.1, the AAS additionally defines a **goal-driven and adaptive execution model** in which the Orchestration Agent can:

* Interpret a high-level research objective.
* Define success criteria.
* Create an initial execution plan.
* Select appropriate agents dynamically.
* Execute research actions.
* Observe intermediate results.
* Evaluate results against the research objective.
* Replan when results are insufficient.
* Repeat, skip, or introduce tasks when required.
* Determine when the research objective has been sufficiently satisfied.
* Request user intervention when autonomous execution cannot reliably continue.

This document acts as the primary reference for implementing the multi-agent system and complements the Functional Specification Document (FSD) and the System Architecture Document (SAD).

---

# 2. Scope

This document covers only the **AI Layer** of the overall system architecture.

It defines:

* AI agent responsibilities
* Agent capabilities
* Agent reasoning strategies
* Context access methods
* Communication mechanisms
* Memory usage
* Tool utilization
* Failure recovery
* Agent collaboration
* Goal-driven execution
* Dynamic planning
* Intermediate result evaluation
* Workflow replanning
* Controlled autonomous execution

Infrastructure components such as the Project Context Manager, Vector Database, Memory Manager, API Gateway, Authentication, and External Services are documented within the System Architecture Document (SAD) and are referenced here only where necessary.

---

# 3. Relationship with System Architecture

The Agentic AI Research Assistant follows a **Five-Layer Enterprise Architecture**.

```text
Presentation Layer
(Tauri + React)
        ↓
Application Layer
(API Gateway + Authentication + Session Manager)
        ↓
AI Layer
(This Document)
        ↓
Platform Layer
│
├── Project Context Manager
├── Workspace Services
├── Knowledge Services
├── Memory Services
└── Storage Services
        ↓
External Services
├── LLM Providers
├── Semantic Scholar
├── CrossRef
├── arXiv
└── OpenAlex
```

This document focuses exclusively on the **AI Layer**, which is responsible for intelligent decision-making and task execution.

The AI Layer depends on the Platform Layer for contextual knowledge but does not directly access the filesystem, vector database, or persistent storage.

The AI Layer operates through a **goal-driven control loop** managed by the Orchestration Agent.

```text
Research Goal
      ↓
Goal Understanding
      ↓
Success Criteria
      ↓
Initial Plan
      ↓
Agent Selection
      ↓
Agent Execution
      ↓
Observation
      ↓
Evaluation
      ↓
Goal Satisfied?
   ↙         ↘
 Yes          No
  ↓            ↓
Finish       Replan
               ↓
        Agent Selection
```

The exact sequence of specialized agents is therefore **not fixed for every research objective**.

---

# 4. AI Layer Overview

The AI Layer consists of multiple specialized agents that collaborate to perform complex research tasks.

Each specialized agent is designed with a single responsibility and executes only the tasks assigned by the Orchestration Agent.

The system combines **specialized domain agents** with a **goal-driven Orchestration Agent**.

The Orchestration Agent is responsible for determining:

* What needs to be accomplished.
* Which agent should act next.
* What context that agent requires.
* Whether the result is sufficient.
* Whether additional work is required.
* Whether the current plan should be modified.
* When the overall objective has been achieved.

Therefore, specialized agents remain focused on their individual responsibilities while the Orchestration Agent provides adaptive intelligence across the entire workflow.

This design provides:

* High cohesion
* Low coupling
* Independent reasoning
* Modular implementation
* Easy scalability
* Simplified testing
* Dynamic workflow execution
* Controlled autonomy

---

# 5. Layered AI Architecture

The AI Layer is internally divided into three logical layers.

---

## 5.1 Coordinator Layer

Responsible for:

* Goal interpretation
* Success-criteria identification
* Workflow planning
* Dynamic task selection
* Agent coordination
* Intermediate-result evaluation
* Workflow replanning
* Execution monitoring
* Failure handling
* Final response aggregation

### Agent

* Orchestration Agent

---

## 5.2 Knowledge Layer

Responsible for acquiring and understanding research knowledge.

### Agents

* Literature Search Agent
* Paper Analysis Agent
* Literature Review Agent
* Research Gap Agent

### Responsibilities

* Retrieve research papers
* Analyze research papers
* Generate structured summaries
* Compare research works
* Build literature reviews
* Identify research gaps
* Produce structured research knowledge

These agents may be invoked:

* Once
* Multiple times
* Conditionally
* In different orders

depending on the current research objective and workflow state.

---

## 5.3 Writing & Publication Layer

Responsible for transforming research knowledge into publication-ready content.

### Agents

* Outline Generation Agent
* Academic Writing Agent
* Citation Agent
* Conference Recommendation Agent
* Journal Recommendation Agent
* Reviewer Simulation Agent

### Responsibilities

* Generate research outlines
* Improve academic writing
* Generate citations
* Recommend publication venues
* Simulate peer review
* Produce publication-ready outputs

These agents may also be invoked conditionally based on intermediate results.

---

# 6. AI Communication Model

The AI Layer communicates through the Orchestration Agent.

AI agents do not communicate directly with one another.

```text
                    User
                      │
                      ▼
              Presentation Layer
                      │
                      ▼
              Application Layer
                 (API Gateway)
                      │
                      ▼
              Coordinator Layer
            (Orchestration Agent)
                      │
          ┌───────────┴───────────┐
          ▼                       ▼
   Knowledge Layer      Writing & Publication Layer
          │                       │
          └───────────┬───────────┘
                      │
                      ▼
               Platform Layer
         (Project Context Manager)
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
      Workspace    Knowledge   Memory & Storage
       Services     Services       Services
                      │
                      ▼
              External Services
```

The communication model remains centralized.

However, the **decision about which agent communicates next is now dynamic**.

For example:

```text
Orchestrator
     │
     ▼
Literature Search
     │
     ▼
Evaluate Result
     │
     ├── Sufficient → Literature Review
     │
     └── Insufficient → Literature Search Again
```

Thus, the Orchestration Agent acts as both:

1. **Coordinator**, and
2. **Adaptive decision-maker**

without performing the specialized research tasks itself.

---

# 7. Common Agent Interface

Every AI agent follows a standardized execution interface.

## Inputs

Each agent receives:

* Task Request
* User Instructions
* Research Goal, when relevant
* Relevant Project Context
* Previous Agent Outputs
* Conversation History, if required
* Current Workflow State, when relevant
* Task Constraints
* Expected Output

---

## Processing

Each agent performs:

* Context Retrieval
* Reasoning
* Tool Invocation
* Result Validation
* Output Generation

Specialized agents do **not** determine the overall research workflow.

They are responsible only for completing their assigned task.

---

## Outputs

Each agent produces:

* Structured Response
* Supporting References
* Confidence Level
* Execution Status
* Evidence, where applicable
* Identified Issues, where applicable
* Next-Step Recommendation, when applicable

The `Next-Step Recommendation` is advisory.

The Orchestration Agent remains responsible for deciding whether that recommendation should actually be followed.

---

# 8. Common Agent Execution Lifecycle

The previous lifecycle is extended to support autonomous evaluation and replanning.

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
Initial Planning
      │
      ▼
Context Request
      │
      ▼
Project Context Manager
      │
      ▼
Relevant Context Returned
      │
      ▼
Agent Selection
      │
      ▼
Task Execution
      │
      ▼
Reasoning
      │
      ▼
Tool Execution
      │
      ▼
Structured Output
      │
      ▼
Result Observation
      │
      ▼
Result Evaluation
      │
      ▼
Goal Satisfied?
    ↙        ↘
  Yes         No
   │           │
   ▼           ▼
 Finish      Replan
               │
               ▼
        Select Next Agent
               │
               └──────→ Execute
```

The key addition is the **Observe → Evaluate → Replan** cycle.

This prevents the workflow from being merely:

```text
Agent A → Agent B → Agent C → Agent D
```

and allows it to become:

```text
Goal
 ↓
Agent A
 ↓
Evaluate
 ↓
Agent B
 ↓
Evaluate
 ↓
Agent A again
 ↓
Evaluate
 ↓
Agent C
 ↓
Finish
```

The actual execution path depends on the state of the research objective.

---

# 8.1 Agent Execution State

The Orchestration Agent shall maintain the current state of the autonomous workflow.

The state may include:

* Research Goal
* Success Criteria
* Current Plan
* Current Agent
* Completed Tasks
* Pending Tasks
* Agent Outputs
* Evidence Collected
* Unresolved Questions
* Evaluation Results
* Current Iteration
* Confidence
* Workflow Status

This state is available through the Platform Layer's shared memory services.

---

# 8.2 Controlled Autonomous Execution

Autonomous execution must remain bounded.

The system shall enforce:

* Maximum iterations
* Maximum execution time
* Maximum LLM calls
* Maximum external API calls
* User cancellation
* Failure recovery limits

The Orchestration Agent must not continue executing indefinitely simply because the goal has not yet been satisfied.

---

# 9. Coordinator Layer

The **Coordinator Layer** is responsible for controlling the execution of the entire AI system.

Unlike the Knowledge Layer and Writing & Publication Layer, the Coordinator Layer does **not perform domain-specific research tasks** such as literature analysis or academic writing.

Instead, it acts as the central decision-maker that:

* Understands the user's research objective.
* Defines the desired outcome.
* Establishes success criteria.
* Creates an initial execution plan.
* Selects appropriate agents.
* Provides relevant context.
* Monitors agent execution.
* Observes intermediate results.
* Evaluates results against the objective.
* Determines whether additional work is required.
* Dynamically replans the workflow.
* Determines when the objective has been sufficiently satisfied.
* Aggregates the final outputs.

The Coordinator Layer currently consists of a single intelligent agent.

---

# 9.1 Orchestration Agent

## Layer

Coordinator Layer

---

## Purpose

The Orchestration Agent acts as the central intelligence of the Agentic AI Research Assistant.

Its primary responsibility is to understand the user's objective, determine what must be accomplished, create an initial plan, select and invoke the appropriate AI agents, observe their results, evaluate those results, and dynamically determine the next action until the research objective is sufficiently satisfied.

The Orchestration Agent **never performs specialized research tasks directly**.

Instead, it delegates specialized work to the appropriate agents while maintaining the overall workflow state.

---

# Responsibilities

The Orchestration Agent shall:

* Interpret user requests.
* Identify the user's research objective.
* Determine expected outcomes.
* Define success criteria.
* Retrieve relevant project context.
* Generate an initial execution plan.
* Select appropriate AI agents.
* Determine execution order.
* Pass relevant context to downstream agents.
* Execute tasks sequentially or in parallel where appropriate.
* Observe intermediate agent outputs.
* Evaluate intermediate results.
* Identify missing or insufficient evidence.
* Determine whether additional work is required.
* Repeat agents when necessary.
* Skip unnecessary tasks.
* Introduce new tasks when required.
* Dynamically modify the execution plan.
* Handle failures and retries.
* Request user intervention when necessary.
* Determine goal completion.
* Aggregate responses.
* Return the final result to the user.

---

# Inputs

The Orchestration Agent receives information from three primary sources.

## User Inputs

* Research Topic
* User Prompt
* Research Goal
* Keywords
* Uploaded Files, if any
* Active Workspace
* User Constraints
* User Instructions

---

## Platform Inputs

* Project Context
* Workspace Metadata
* Conversation History
* User Preferences
* Previous Agent Outputs
* Research Evidence
* Current Workflow State

---

## System Inputs

* Available Agents
* Agent Capabilities
* Agent Health Status
* Available Tools
* Execution Limits
* Current Execution State

---

# Outputs

The Orchestration Agent produces:

* Goal Interpretation
* Success Criteria
* Initial Execution Plan
* Agent Invocation Requests
* Context Distribution Requests
* Intermediate Evaluation Results
* Updated Execution Plan
* Workflow Status
* Execution Logs
* Aggregated Response
* Final User Response

---

# 9.2 Goal Understanding

The first responsibility of the Orchestration Agent is to understand the user's high-level objective.

It should determine:

* What the user wants to accomplish.
* What type of research outcome is expected.
* What information is required.
* What constraints apply.
* What project context is relevant.

### Example

User:

> "Identify promising research gaps in federated learning for healthcare and propose a research direction."

The Orchestration Agent interprets the request as:

```text
Research Goal:
Identify meaningful research gaps.

Domain:
Federated Learning + Healthcare

Expected Outcome:
Research gaps + supporting evidence
+ proposed research direction

Required Evidence:
Relevant academic literature
Paper limitations
Methodological differences
Unresolved problems
```

The Orchestration Agent does not itself identify the research gap.

It determines **what must be done to identify it**.

---

# 9.3 Success Criteria

After understanding the goal, the Orchestration Agent establishes criteria that can be used to determine whether the objective has been sufficiently satisfied.

For example:

```text
Goal:
Identify a meaningful research gap.

Success Criteria:
✓ Relevant literature analyzed
✓ Multiple research approaches compared
✓ Limitations identified
✓ Evidence supporting the gap collected
✓ Gap evaluated
✓ Potential research direction proposed
```

Success criteria may be adjusted during execution if the research objective becomes clearer.

---

# 9.4 Initial Planning

The Orchestration Agent creates an initial plan based on:

* Research goal.
* Success criteria.
* Available project context.
* Available agents.
* Existing research evidence.
* User constraints.

Example:

```text
Initial Plan

1. Search relevant literature
2. Analyze selected papers
3. Compare methodologies
4. Generate literature synthesis
5. Identify research gaps
6. Evaluate gap strength
7. Generate research direction
```

This plan is **not immutable**.

It represents the initial hypothesis about how the goal can be achieved.

---

# 9.5 Dynamic Agent Selection

Before executing each task, the Orchestration Agent determines which agent is most appropriate for the current state.

Possible selections include:

* Literature Search Agent
* Paper Analysis Agent
* Literature Review Agent
* Research Gap Agent
* Outline Generation Agent
* Academic Writing Agent
* Citation Agent
* Conference Recommendation Agent
* Journal Recommendation Agent
* Reviewer Simulation Agent

Selection is based on:

* Current research goal.
* Current workflow state.
* Success criteria.
* Previous outputs.
* Available evidence.
* Missing information.
* Agent capabilities.
* Agent health.
* Execution constraints.

---

# 9.6 Agent Execution

Once an agent has been selected, the Orchestration Agent constructs a task request containing only the information required for that agent.

Conceptually:

```text
Task Request

Task ID
Target Agent
Research Goal
Current Objective
Context Package
Previous Relevant Results
Constraints
Expected Output
Priority
```

The selected agent then performs its specialized task.

The Orchestration Agent remains responsible for the overall workflow.

---

# 9.7 Observation of Intermediate Results

After an agent completes execution, the Orchestration Agent observes the result.

It records:

* Generated output.
* Supporting evidence.
* Sources.
* Confidence.
* Errors.
* Missing information.
* Unresolved questions.
* Agent recommendations.

Example:

```text
Literature Search Result

Papers Found: 8
Relevant Papers: 5
Coverage: Moderate
Missing Area: Healthcare privacy-preserving FL
Recommendation: Additional targeted search
```

The result becomes part of the current workflow state.

---

# 9.8 Intermediate Result Evaluation

The Orchestration Agent evaluates whether the result is sufficient for the current objective.

Evaluation includes:

### Relevance

Does the result address the current research objective?

### Completeness

Does it provide enough information?

### Evidence

Are important claims supported by appropriate sources?

### Quality

Is the result useful enough to proceed?

### Confidence

Is there sufficient confidence to continue?

### Goal Progress

Has the result moved the workflow meaningfully closer to the final objective?

---

# 9.9 Decision Making

After evaluation, the Orchestration Agent chooses one of several actions.

```text
Evaluation
    │
    ├── Goal Satisfied
    │       ↓
    │     Finish
    │
    ├── More Evidence Required
    │       ↓
    │     Search / Analyze
    │
    ├── Current Result Requires Refinement
    │       ↓
    │     Repeat / Refine Agent
    │
    ├── Different Capability Required
    │       ↓
    │     Select Different Agent
    │
    └── Cannot Continue Reliably
            ↓
       User Intervention
```

This decision-making loop is what makes the workflow adaptive rather than purely linear.

---

# 9.10 Dynamic Replanning

If the current plan is insufficient, the Orchestration Agent creates an updated plan.

### Example

Initial execution:

```text
Search
 ↓
Analyze
 ↓
Research Gap
```

After evaluation:

```text
Research Gap Evidence: Weak
```

The Orchestration Agent may replan:

```text
Search
 ↓
Analyze
 ↓
Research Gap
 ↓
Evaluate
 ↓
Evidence Weak
 ↓
Refine Search Query
 ↓
Search Additional Literature
 ↓
Analyze Additional Papers
 ↓
Research Gap Again
 ↓
Evaluate
 ↓
Generate Research Direction
```

The system therefore does not blindly continue executing the original plan.

---

# 9.11 Repetition Rules

The Orchestration Agent may repeat an agent when:

* Evidence is insufficient.
* The previous input was incomplete.
* The search query needs refinement.
* Additional documents are required.
* The result failed validation.
* The research objective has evolved.

However, repeated execution should provide a meaningful change in input, context, or strategy where possible.

The system should avoid simply repeating the same request without modification.

---

# 9.12 Skipping Rules

The Orchestration Agent may skip an agent when its functionality is not required.

For example, if the user asks:

> "Improve the grammar of this paragraph."

The system does not need to execute:

```text
Literature Search
Paper Analysis
Literature Review
Research Gap
```

It can directly select:

```text
Academic Writing Agent
```

Similarly, if a goal has already been sufficiently satisfied, unnecessary downstream agents should not be executed.

---

# 9.13 Parallel Execution

Independent tasks may be executed in parallel.

For example:

```text
                 Orchestrator
                      │
       ┌──────────────┼──────────────┐
       ▼              ▼              ▼
   Citation       Conference       Journal
     Agent        Recommendation   Recommendation
                      Agent            Agent
       │              │              │
       └──────────────┼──────────────┘
                      ▼
                   Evaluate
```

Parallel execution shall only be used when the tasks do not have dependencies on one another.

---

# 9.14 Goal Completion

The Orchestration Agent determines that the workflow is complete when the success criteria have been sufficiently satisfied.

Before termination, it should verify:

* Required outputs exist.
* Required evidence has been collected.
* Major research questions are addressed.
* Critical missing information has been resolved or disclosed.
* The result meets the user's requested objective.
* No additional agent execution is necessary.

The final response can then be generated.

---

# 9.15 User Intervention

The Orchestration Agent shall request user intervention when:

* The research objective is ambiguous.
* Multiple materially different research directions are possible.
* Required information is unavailable.
* Confidence is too low.
* Execution limits are reached.
* An important decision requires researcher judgment.
* Autonomous execution cannot reliably proceed.

The user may:

* Provide clarification.
* Approve a proposed direction.
* Modify the research goal.
* Provide additional information.
* Continue execution.
* Stop execution.

---

# 9.16 Workflow State

The Orchestration Agent maintains a logical workflow state containing:

```text
Workflow State

- Workflow ID
- Workspace ID
- Research Goal
- Success Criteria
- Current Plan
- Current Task
- Completed Tasks
- Pending Tasks
- Agent Outputs
- Evidence
- Unresolved Questions
- Evaluation Results
- Current Iteration
- Confidence
- Workflow Status
```

Possible workflow states include:

```text
CREATED
PLANNING
EXECUTING
OBSERVING
EVALUATING
REPLANNING
WAITING_FOR_USER
COMPLETED
FAILED
CANCELLED
```

---

# 9.17 Reasoning Strategy

The Orchestration Agent uses **goal-driven hierarchical planning with iterative evaluation and replanning**.

Its reasoning process consists of:

### Goal Recognition

Determine the user's desired outcome.

### Success-Criteria Definition

Determine what constitutes sufficient completion.

### Task Decomposition

Break the objective into potential executable tasks.

### Initial Planning

Construct an initial execution strategy.

### Dynamic Agent Selection

Choose the most appropriate agent for the current state.

### Context Allocation

Provide each agent only the relevant information required for its task.

### Result Observation

Collect outputs and evidence.

### Result Evaluation

Assess progress toward the goal.

### Replanning

Modify the workflow when the current plan is insufficient.

### Goal Verification

Determine whether the objective has been sufficiently satisfied.

### Response Aggregation

Combine validated results into the final response.

---

# 9.18 Context Access

The Orchestration Agent **does not directly access project files**.

All contextual information is requested through the **Project Context Manager**.

### Context Source

Project Context Manager

### Access Mode

Read / Write through defined platform interfaces

### Retrieved Context

* Relevant Documents
* Project Metadata
* Conversation History
* Previous Agent Outputs
* Workspace Information
* Research Evidence
* Workflow State

The Orchestration Agent may update workflow-related state through the appropriate Platform Layer services.

---

# 9.19 Tool Access

The Orchestration Agent has access to orchestration utilities only.

### Internal Tools

* Workflow Planner
* Agent Registry
* Task Scheduler
* Execution Manager
* Result Evaluator
* Workflow State Manager
* Response Aggregator

### Platform Services

* Context Retrieval Service
* Memory Manager
* Workspace Manager
* Workflow State Storage

### External Services

None directly.

The Orchestration Agent does **not** directly call:

* LLM APIs
* Semantic Scholar
* arXiv
* CrossRef
* OpenAlex

Those services are invoked by specialized agents.

---

# 9.20 Communication Protocol

The Orchestration Agent communicates with:

### Platform Layer

Requests:

* Context Retrieval
* Memory Updates
* Workspace Information
* Workflow State Updates

### Knowledge Layer

Delegates tasks to:

* Literature Search Agent
* Paper Analysis Agent
* Literature Review Agent
* Research Gap Agent

### Writing & Publication Layer

Delegates tasks to:

* Outline Generation Agent
* Academic Writing Agent
* Citation Agent
* Conference Recommendation Agent
* Journal Recommendation Agent
* Reviewer Simulation Agent

### User Interface

Returns:

* Workflow Progress
* Intermediate Results where appropriate
* User Intervention Requests
* Final Responses
* Error Messages

---

# 9.21 Execution Modes

The Orchestration Agent supports:

## Sequential Execution

Used when one task depends on another.

```text
Paper Analysis
      ↓
Literature Review
      ↓
Research Gap
```

---

## Parallel Execution

Used when independent tasks can execute simultaneously.

```text
Conference Recommendation
Journal Recommendation
Citation Generation
```

---

## Conditional Execution

Used when the next action depends on an intermediate result.

```text
Evaluate Literature Coverage
        │
   ┌────┴────┐
   │         │
Sufficient  Insufficient
   │         │
   ▼         ▼
Continue   Search Again
```

---

## Iterative Execution

Used when the system must repeatedly execute and evaluate actions until the required outcome is reached.

```text
Search
  ↓
Evaluate
  ↓
Insufficient
  ↓
Refine Search
  ↓
Search Again
  ↓
Evaluate
  ↓
Sufficient
```

This **iterative execution mode is the key addition** required for the system to behave as a genuinely agentic workflow.

---

# 9.22 Failure Recovery

If an agent fails, the Orchestration Agent may:

1. Validate whether the failure is recoverable.
2. Retry execution.
3. Refresh or modify the context.
4. Select an alternative strategy.
5. Select an alternative agent where appropriate.
6. Continue with partial results if safe.
7. Replan the workflow.
8. Request user intervention if necessary.

---

# 9.23 Constraints

The Orchestration Agent shall **not**:

* Perform literature analysis.
* Generate paper summaries.
* Generate literature reviews itself.
* Identify research gaps itself.
* Improve academic writing itself.
* Generate citations itself.
* Recommend journals itself.
* Recommend conferences itself.
* Simulate reviewers itself.
* Directly access the filesystem.
* Directly access the vector database.
* Modify project files without the appropriate user-authorized platform operation.

Its responsibility remains **goal management, orchestration, evaluation, and workflow control**.

---

# 9.24 Performance Requirements

The Orchestration Agent shall:

* Minimize unnecessary agent execution.
* Avoid duplicate requests.
* Reuse available project context.
* Reuse valid intermediate results.
* Maximize parallel execution where appropriate.
* Avoid unnecessary LLM calls.
* Terminate when the goal is sufficiently satisfied.
* Avoid indefinite autonomous execution.

---

# 9.25 Agent Capability Summary

| Capability                  | Supported |
| --------------------------- | :-------: |
| Goal Recognition            |     ✓     |
| Success-Criteria Definition |     ✓     |
| Intent Recognition          |     ✓     |
| Initial Planning            |     ✓     |
| Dynamic Agent Selection     |     ✓     |
| Task Decomposition          |     ✓     |
| Context Retrieval           |     ✓     |
| Context Allocation          |     ✓     |
| Sequential Execution        |     ✓     |
| Parallel Execution          |     ✓     |
| Conditional Execution       |     ✓     |
| Iterative Execution         |     ✓     |
| Intermediate Observation    |     ✓     |
| Result Evaluation           |     ✓     |
| Dynamic Replanning          |     ✓     |
| Agent Repetition            |     ✓     |
| Agent Skipping              |     ✓     |
| Goal Completion Detection   |     ✓     |
| User Intervention           |     ✓     |
| Failure Recovery            |     ✓     |
| Response Aggregation        |     ✓     |
| Literature Analysis         |     ✗     |
| Academic Writing            |     ✗     |
| Citation Generation         |     ✗     |

---

# 9.26 Coordinator Layer Workflow

The updated Coordinator workflow is:

```text
User Research Goal
        │
        ▼
Goal Recognition
        │
        ▼
Define Success Criteria
        │
        ▼
Create Initial Plan
        │
        ▼
Select Next Agent
        │
        ▼
Dispatch Task
        │
        ▼
Monitor Execution
        │
        ▼
Observe Result
        │
        ▼
Evaluate Result
        │
        ▼
Goal Satisfied?
     /       \
   YES        NO
    │          │
    ▼          ▼
 Finish      Replan
               │
               ▼
        Select Next Agent
               │
               └──────────► Dispatch Task
```

This replaces the previous primarily linear coordinator workflow with a **closed-loop goal-oriented execution model**, while keeping the same Coordinator/Knowledge/Writing architecture. 

---

# 10. Knowledge Layer

The **Knowledge Layer** is responsible for acquiring, analyzing, synthesizing, and evaluating research knowledge.

It consists of four specialized AI agents:

1. Literature Search Agent
2. Paper Analysis Agent
3. Literature Review Agent
4. Research Gap Agent

The responsibilities and core capabilities of these agents remain the same.

The primary update in Version 2.1 is that these agents can now participate in **iterative and conditional execution** controlled by the Orchestration Agent.

They do not control the overall workflow themselves.

---

# 10.1 Knowledge Layer Execution Model

The Knowledge Layer operates under the control of the Orchestration Agent.

```text id="0p9q5v"
                  Orchestration Agent
                         │
                         ▼
                  Current Research Need
                         │
              ┌──────────┼──────────┐
              ▼          ▼          ▼
          Literature   Paper      Literature
           Search     Analysis      Review
              │          │           │
              └──────────┼───────────┘
                         ▼
                  Research Gap
                         │
                         ▼
                   Result Evaluation
                         │
                    ┌────┴────┐
                    ▼         ▼
                 Sufficient  Insufficient
                    │         │
                    ▼         ▼
                 Continue   Replan
                              │
                              └──────► Knowledge Agent
```

The exact order is determined at runtime.

---

# 10.2 Literature Search Agent

## Layer

Knowledge Layer

## Purpose

Retrieve relevant academic literature from external research sources based on the current research objective.

The Literature Search Agent may be invoked directly by the user or dynamically by the Orchestration Agent.

---

## Inputs

* Research Topic
* Search Query
* Keywords
* Research Goal
* Search Filters
* Workspace Context
* Previous Search Results
* Unresolved Research Questions

---

## Outputs

The agent produces:

* Relevant Research Papers
* Paper Metadata
* Search Results
* Search Coverage
* Search Quality Indicators
* Sources
* Identified Information Gaps
* Suggested Search Refinements

---

## Tools / APIs

The agent may use:

* Semantic Scholar
* arXiv
* CrossRef
* OpenAlex

The agent may also use the Project Context Manager to identify existing papers and avoid unnecessary duplicate searches.

---

# 10.2.1 Prompt Strategy

The Literature Search Agent prompt should instruct the agent to:

1. Understand the research objective.
2. Construct appropriate academic search queries.
3. Search available academic sources.
4. Remove duplicate results.
5. Rank relevant papers.
6. Identify gaps in search coverage.
7. Report whether additional searching may be beneficial.

The prompt should **not** instruct the agent to independently control the entire research workflow.

The Orchestration Agent remains responsible for deciding whether another search should be performed.

---

# 10.2.2 Context Access

The Literature Search Agent may access:

* Research Goal
* Workspace Metadata
* Existing Literature
* Previous Search Results
* Relevant Project Context
* Previous Agent Outputs

Context is obtained through the Project Context Manager.

The agent does not directly access workspace files or databases.

---

# 10.2.3 Memory Access

The agent may read:

* Previously discovered papers
* Previous search results
* Saved literature
* Research topic information

The agent may write:

* New paper metadata
* Search results
* Search summaries
* Search-related observations

---

# 10.2.4 Agentic Behavior

The Literature Search Agent itself does not autonomously decide to continue executing.

Instead, it can report:

```text id="jdb5ri"
Search Result

Relevant Papers: 6
Coverage: Moderate
Missing Area:
Healthcare privacy-preserving approaches

Suggested Action:
Perform targeted search
```

The Orchestration Agent evaluates this information.

It may then decide:

```text id="e2d7h1"
Search Again
```

or:

```text id="akqg2r"
Continue to Paper Analysis
```

This maintains the separation between **specialized execution** and **workflow-level autonomy**.

---

# 10.2.5 Constraints

The Literature Search Agent shall:

* Prefer authoritative academic sources.
* Avoid duplicate papers.
* Return source information.
* Avoid unsupported claims about research.
* Respect API limits.
* Return partial results if some sources fail.

---

# 10.2.6 Failure Handling

If an academic API fails:

```text id="w4z12x"
API Failure
    │
    ▼
Retry
    │
    ▼
Alternative Source
    │
    ▼
Partial Results
```

The failure and available results are returned to the Orchestration Agent.

The Orchestration Agent determines whether the workflow should:

* Continue.
* Retry.
* Search another source.
* Replan.
* Request user intervention.

---

# 10.3 Paper Analysis Agent

## Layer

Knowledge Layer

## Purpose

Analyze research papers and extract structured research information.

The Paper Analysis Agent converts unstructured research documents into structured knowledge that can be consumed by other agents.

---

## Inputs

* Research Papers
* Paper Metadata
* Research Goal
* Workspace Context
* Literature Search Results
* Existing Paper Analysis
* Specific Analysis Requirements

---

## Outputs

* Paper Summary
* Research Objective
* Problem Statement
* Methodology
* Algorithms
* Dataset Information
* Experimental Setup
* Results
* Strengths
* Limitations
* Future Work
* Evidence
* Confidence
* Missing Information

---

# 10.3.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Analyze the supplied paper.
2. Extract structured information.
3. Distinguish explicit findings from inferred information.
4. Associate important claims with source sections where possible.
5. Identify limitations and future work.
6. Report missing information rather than inventing it.

---

# 10.3.2 Context Access

The agent may retrieve:

* Selected research papers.
* Relevant workspace files.
* Existing paper summaries.
* Research goals.
* Previous analysis results.

All context is provided through the Project Context Manager.

---

# 10.3.3 Memory Access

The agent may read:

* Previous paper analyses.
* Existing literature summaries.
* Research notes.

The agent may write:

* Structured paper analysis.
* Extracted findings.
* Limitations.
* Methodology information.
* Evidence.

---

# 10.3.4 Agentic Behavior

The Paper Analysis Agent may indicate that additional analysis is required.

Example:

```text id="o5qj2q"
Analysis Status: Partial

Missing:
Experimental details

Reason:
Information unavailable in supplied document.

Suggested Action:
Analyze supplementary material or locate additional source.
```

The Orchestration Agent determines what happens next.

Possible actions:

```text id="6as3kj"
Retrieve Additional Context
        OR
Search Additional Source
        OR
Analyze Another Paper
        OR
Continue
```

---

# 10.3.5 Constraints

The agent shall:

* Base extracted information on available sources.
* Clearly identify uncertainty.
* Avoid fabricated research results.
* Preserve technical terminology where possible.
* Maintain source traceability.

---

# 10.3.6 Failure Handling

If paper processing fails:

* Retry parsing.
* Request additional document context.
* Continue with other available papers.
* Return partial analysis.
* Report the failure to the Orchestration Agent.

---

# 10.4 Literature Review Agent

## Layer

Knowledge Layer

## Purpose

Synthesize multiple research papers into a structured and comparative literature review.

---

## Inputs

* Paper Analyses
* Research Papers
* Research Goal
* Workspace Context
* Existing Literature Review
* Research Questions

---

## Outputs

* Structured Literature Review
* Research Trends
* Methodology Comparison
* Dataset Comparison
* Research Evolution
* Similarities
* Differences
* Evidence Coverage
* Unresolved Questions

---

# 10.4.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Compare multiple research works.
2. Identify common themes.
3. Identify methodological differences.
4. Identify trends.
5. Organize findings logically.
6. Support claims using the supplied research sources.
7. Identify areas where the literature is insufficient.

---

# 10.4.2 Context Access

The agent may access:

* Paper analyses.
* Relevant research papers.
* Research notes.
* Research goal.
* Existing literature review.
* Previous research findings.

---

# 10.4.3 Memory Access

The agent may read:

* Previous literature reviews.
* Paper analyses.
* Stored research findings.

The agent may write:

* Literature review drafts.
* Comparison tables.
* Research trends.
* Evidence summaries.

---

# 10.4.4 Agentic Behavior

The Literature Review Agent can provide an evidence-coverage assessment.

Example:

```text id="9of3ep"
Literature Coverage

Methodology Coverage: High
Dataset Coverage: Moderate
Healthcare Context: Low

Conclusion:
Additional literature recommended.
```

The Orchestration Agent may respond by:

```text id="j5c2p3"
Replan
   ↓
Literature Search Agent
   ↓
Additional Papers
   ↓
Paper Analysis Agent
   ↓
Literature Review Agent
```

Thus, literature synthesis can become an iterative process.

---

# 10.4.5 Constraints

The Literature Review Agent shall:

* Use multiple sources where available.
* Avoid treating a single paper as representative of an entire research field.
* Maintain source references.
* Distinguish evidence from interpretation.
* Avoid unsupported generalizations.

---

# 10.4.6 Failure Handling

If the literature review cannot be generated:

* Check whether sufficient paper analyses exist.
* Request additional analysis.
* Return a partial synthesis if possible.
* Inform the Orchestration Agent.

---

# 10.5 Research Gap Agent

## Layer

Knowledge Layer

## Purpose

Identify meaningful research gaps, unresolved problems, and potential future research directions based on available literature.

---

## Inputs

* Literature Review
* Paper Analyses
* Research Papers
* Research Goal
* Workspace Context
* Research Questions
* Existing Research Gap Results

---

## Outputs

* Candidate Research Gaps
* Supporting Evidence
* Unresolved Problems
* Research Limitations
* Future Research Directions
* Gap Strength
* Confidence
* Evidence Requirements

---

# 10.5.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Examine limitations across the literature.
2. Identify recurring unresolved problems.
3. Compare existing approaches.
4. Detect areas with insufficient research.
5. Distinguish genuine gaps from merely unexplored ideas.
6. Provide evidence supporting each proposed gap.
7. Estimate confidence based on available evidence.

---

# 10.5.2 Context Access

The agent may retrieve:

* Literature reviews.
* Paper analyses.
* Research papers.
* Project notes.
* Existing research gaps.
* Research goals.

---

# 10.5.3 Memory Access

The agent may read:

* Previous research gap reports.
* Literature reviews.
* Paper analyses.
* Research findings.

The agent may write:

* Research gap reports.
* Gap evidence.
* Research directions.
* Confidence assessments.

---

# 10.5.4 Agentic Behavior

The Research Gap Agent shall explicitly distinguish between:

### Strongly Supported Gap

Supported by multiple pieces of evidence.

### Potential Gap

Promising but requiring additional evidence.

### Unsupported Idea

Insufficient evidence to establish a research gap.

Example:

```text id="3m2g0g"
Candidate Gap

Evidence: Moderate
Confidence: Medium
Status: Potential Gap

Additional Evidence Required:
Healthcare-specific datasets
```

The Orchestration Agent may then decide:

```text id="b0k6cq"
Search Healthcare Datasets
        ↓
Analyze Additional Papers
        ↓
Evaluate Gap Again
```

---

# 10.5.5 Constraints

The Research Gap Agent shall:

* Avoid claiming novelty without supporting evidence.
* Clearly distinguish gaps from suggestions.
* Provide supporting literature.
* Avoid inventing unresolved problems.
* Report uncertainty.

---

# 10.5.6 Failure Handling

If insufficient literature exists:

* Report insufficient evidence.
* Identify missing areas.
* Return candidate gaps with appropriate confidence.
* Allow the Orchestration Agent to initiate additional research.

---

# 10.6 Knowledge Layer Inter-Agent Relationship

The agents remain independent.

They do not directly invoke each other.

```text id="zrqv4u"
                 Orchestration Agent
                         │
             ┌───────────┼───────────┐
             ▼           ▼           ▼
       Literature     Paper       Literature
         Search      Analysis       Review
             │           │           │
             └───────────┼───────────┘
                         ▼
                   Research Gap
```

The Orchestration Agent can dynamically change the path.

For example:

### Workflow A

```text id="5qbbp3"
Search
 ↓
Analysis
 ↓
Review
 ↓
Gap
```

### Workflow B

```text id="o0p7lo"
Existing Workspace Context
 ↓
Paper Analysis
 ↓
Gap
```

### Workflow C

```text id="e8j5cv"
Search
 ↓
Analysis
 ↓
Gap
 ↓
Gap Evidence Weak
 ↓
Search Again
 ↓
Analysis
 ↓
Gap Again
```

All three are valid executions of the same architecture.

---

# 10.7 Knowledge Layer Shared Execution Contract

All Knowledge Agents follow a common contract:

```text id="2b4s5x"
Input
 ↓
Context Retrieval
 ↓
Specialized Reasoning
 ↓
Tool Usage
 ↓
Output Validation
 ↓
Structured Result
 ↓
Orchestrator Evaluation
```

The Knowledge Agent does not decide whether the overall workflow is complete.

The Orchestration Agent makes that decision.

---

# 10.8 Knowledge Layer Agent Capability Matrix

| Capability                  | Literature Search | Paper Analysis | Literature Review | Research Gap |
| --------------------------- | :---------------: | :------------: | :---------------: | :----------: |
| Academic Search             |         ✓         |        —       |         —         |       —      |
| Paper Retrieval             |         ✓         |        —       |         —         |       —      |
| Paper Analysis              |         —         |        ✓       |         ✓         |       ✓      |
| Summarization               |         ✓         |        ✓       |         ✓         |       ✓      |
| Comparison                  |         —         |        ✓       |         ✓         |       ✓      |
| Trend Analysis              |         —         |        —       |         ✓         |       ✓      |
| Gap Identification          |         —         |        ✓       |         ✓         |       ✓      |
| Evidence Evaluation         |         ✓         |        ✓       |         ✓         |       ✓      |
| Context Retrieval           |         ✓         |        ✓       |         ✓         |       ✓      |
| Iterative Execution         |         ✓         |        ✓       |         ✓         |       ✓      |
| Autonomous Workflow Control |         —         |        —       |         —         |       —      |
| Goal Completion Decision    |         —         |        —       |         —         |       —      |

The final two capabilities remain the responsibility of the **Orchestration Agent**.

---

# 10.9 Knowledge Layer Design Principle

The Knowledge Layer follows one fundamental rule:

> **Specialized agents reason about research content; the Orchestration Agent reasons about what the system should do next.**

This separation prevents the specialized agents from becoming competing workflow controllers while still allowing them to provide observations and recommendations that influence future actions.

---

# 11. Writing & Publication Layer

The **Writing & Publication Layer** is responsible for transforming research knowledge into structured academic content and publication-oriented outputs.

It consists of six specialized AI agents:

1. Outline Generation Agent
2. Academic Writing Agent
3. Citation Agent
4. Conference Recommendation Agent
5. Journal Recommendation Agent
6. Reviewer Simulation Agent

The existing responsibilities of these agents remain unchanged.

The Version 2.1 update allows these agents to participate in **goal-driven, conditional, iterative, and parallel execution** controlled by the Orchestration Agent.

The Writing & Publication Layer does not control the overall workflow.

---

# 11.1 Writing & Publication Layer Execution Model

```text
                  Orchestration Agent
                         │
                         ▼
                  Current Research Need
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
     Outline          Academic         Citation
      Agent            Writing           Agent
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   Conference         Journal         Reviewer
 Recommendation    Recommendation   Simulation
        │                │                │
        └────────────────┼────────────────┘
                         ▼
                  Result Evaluation
                         │
                    ┌────┴────┐
                    ▼         ▼
                 Sufficient  Insufficient
                    │         │
                    ▼         ▼
                 Continue   Replan
```

The Orchestration Agent determines which Writing & Publication Agent is required at each point.

---

# 11.2 Outline Generation Agent

## Layer

Writing & Publication Layer

## Purpose

Generate a structured research paper outline based on the research objective, available research knowledge, literature review, and identified research gaps.

---

## Inputs

* Research Topic
* Research Goal
* Research Objective
* Literature Review
* Research Gap Report
* Project Context
* Existing Outline
* User Instructions

---

## Outputs

* Research Paper Outline
* Section Structure
* Section Descriptions
* Recommended Ordering
* Key Points for Each Section

---

# 11.2.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Understand the research objective.
2. Review the available research context.
3. Use the literature review and research gaps.
4. Generate an appropriate academic structure.
5. Align sections with the research objective.
6. Identify important points that each section should address.
7. Avoid inventing unsupported research claims.

---

# 11.2.2 Context Access

The agent may retrieve:

* Research Goal
* Literature Review
* Research Gap Report
* Paper Analyses
* Project Notes
* Existing Outline

All context is obtained through the Project Context Manager.

---

# 11.2.3 Memory Access

The agent may read:

* Previous outlines
* Research summaries
* Literature reviews
* Research gap reports

The agent may write:

* Generated outlines
* Outline revisions
* Section recommendations

---

# 11.2.4 Agentic Behavior

The Outline Generation Agent may report structural deficiencies.

Example:

```text
Outline Evaluation

Literature Review: Present
Methodology: Present
Research Gap: Present
Research Evaluation Criteria: Missing
```

The Orchestration Agent may then decide to:

* Request an outline revision.
* Execute the Academic Writing Agent.
* Request additional research.
* Ask the user for clarification.

The Outline Generation Agent itself does not decide the next workflow action.

---

# 11.2.5 Constraints

The agent shall:

* Preserve the intended research direction.
* Maintain academic structure.
* Use available evidence.
* Avoid introducing unsupported sections as established requirements.
* Allow researcher modification.

---

# 11.2.6 Failure Handling

If insufficient research context exists:

* Report missing information.
* Generate a partial outline where possible.
* Request additional context through the Project Context Manager.
* Return the issue to the Orchestration Agent.

---

# 11.3 Academic Writing Agent

## Layer

Writing & Publication Layer

## Purpose

Generate, improve, and refine academic writing using the current research context.

---

## Inputs

* User Draft
* Research Goal
* Research Outline
* Literature Review
* Research Gap Report
* Paper Analyses
* Project Context
* Writing Instructions
* Previous Draft
* Reviewer Feedback

---

## Outputs

* Academic Text
* Improved Draft
* Grammar Corrections
* Academic Tone Improvements
* Readability Improvements
* Structural Suggestions
* Revision Suggestions

---

# 11.3.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Understand the requested writing task.
2. Use relevant research context.
3. Preserve the original meaning where editing existing text.
4. Maintain academic tone.
5. Improve clarity and readability.
6. Avoid unsupported claims.
7. Distinguish generated suggestions from established research findings.

---

# 11.3.2 Context Access

The agent may retrieve:

* Relevant workspace documents.
* Research summaries.
* Literature reviews.
* Research gap reports.
* Research outlines.
* Reviewer feedback.
* Previous approved content.

---

# 11.3.3 Memory Access

The agent may read:

* Previous drafts.
* Approved writing.
* Research terminology.
* User writing preferences.
* Reviewer feedback.

The agent may write:

* Drafts.
* Revision suggestions.
* Approved content when explicitly requested.

---

# 11.3.4 Agentic Behavior

The Academic Writing Agent can participate in iterative refinement.

Example:

```text
Draft
 ↓
Academic Writing
 ↓
Reviewer Simulation
 ↓
Methodology Issue
 ↓
Orchestrator
 ↓
Academic Writing Again
 ↓
Reviewer Simulation Again
```

The Writing Agent does not autonomously initiate the next cycle.

The Orchestration Agent determines whether another writing iteration is required.

---

# 11.3.5 Constraints

The agent shall not:

* Invent research results.
* Fabricate citations.
* Alter experimental findings without user approval.
* Present assumptions as established facts.
* Modify user files without authorization.

---

# 11.3.6 Failure Handling

If writing generation fails:

* Retry generation.
* Reduce or refine context.
* Request additional context.
* Return partial output where appropriate.
* Notify the Orchestration Agent.

---

# 11.4 Citation Agent

## Layer

Writing & Publication Layer

## Purpose

Generate properly formatted academic citations and references.

---

## Supported Styles

* IEEE
* APA
* ACM
* MLA
* Chicago

---

## Inputs

* Paper Metadata
* DOI
* Author Information
* Publication Information
* Citation Style
* Document Context
* Research Sources

---

## Outputs

* In-text Citation
* Reference Entry
* Formatted Citation
* Citation Validation Result

---

# 11.4.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Identify the source.
2. Validate available metadata.
3. Apply the requested citation style.
4. Generate the appropriate reference.
5. Identify incomplete metadata.
6. Avoid fabricating missing bibliographic information.

---

# 11.4.2 Context Access

The agent may access:

* Paper metadata.
* Stored research sources.
* Current document context.
* Existing citation records.

---

# 11.4.3 Memory Access

The agent may read:

* Existing citations.
* Citation style preferences.
* Stored source metadata.

The agent may write:

* Citation records.
* Reference entries.
* Citation validation results.

---

# 11.4.4 Agentic Behavior

The Citation Agent may report citation deficiencies.

Example:

```text
Citation Validation

References Checked: 24
Complete: 21
Incomplete: 3

Missing:
- Publication year
- DOI
```

The Orchestration Agent may then decide whether to:

* Retrieve metadata.
* Search an academic source.
* Continue with available citations.
* Request user intervention.

---

# 11.4.5 Constraints

The agent shall:

* Use supported citation styles.
* Preserve source metadata.
* Avoid fabricated references.
* Clearly identify incomplete metadata.

---

# 11.4.6 Failure Handling

If citation metadata cannot be retrieved:

* Retry the source lookup.
* Use available metadata.
* Mark the citation as incomplete.
* Inform the Orchestration Agent.

---

# 11.5 Conference Recommendation Agent

## Layer

Writing & Publication Layer

## Purpose

Recommend relevant academic conferences based on the research topic, scope, methodology, and project context.

---

## Inputs

* Research Topic
* Research Goal
* Abstract
* Keywords
* Research Area
* Research Methodology
* Literature Review
* Project Context

---

## Outputs

* Recommended Conferences
* Relevance Scores
* Matching Criteria
* Recommendation Explanation

---

# 11.5.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Understand the research domain.
2. Identify relevant conference scopes.
3. Compare research characteristics with available conference information.
4. Rank suitable conferences.
5. Explain the basis for recommendations.
6. Identify uncertainty when information is incomplete.

---

# 11.5.2 Context Access

The agent may retrieve:

* Research topic.
* Abstract.
* Keywords.
* Research methodology.
* Literature review.
* Current project context.

---

# 11.5.3 Memory Access

The agent may read:

* Previous publication recommendations.
* Research topic information.
* Publication preferences.

The agent may write:

* Conference recommendations.
* Recommendation explanations.
* Relevance assessments.

---

# 11.5.4 Agentic Behavior

The agent may indicate when recommendations are insufficient.

For example:

```text
Recommendation Quality

Topic Match: High
Scope Match: Moderate
Current Venue Information: Insufficient
```

The Orchestration Agent may then:

```text
Retrieve Additional Information
          OR
Refine Research Scope
          OR
Generate New Recommendations
```

---

# 11.5.5 Constraints

The agent shall:

* Base recommendations on available evidence.
* Avoid guaranteeing acceptance.
* Clearly distinguish relevance from acceptance probability.
* Avoid presenting outdated information as current where current information is unavailable.

---

# 11.5.6 Failure Handling

If publication information is unavailable:

* Retry retrieval.
* Use alternative available sources.
* Return partial recommendations.
* Inform the Orchestration Agent.

---

# 11.6 Journal Recommendation Agent

## Layer

Writing & Publication Layer

## Purpose

Recommend suitable academic journals based on research topic, scope, keywords, and methodology.

---

## Inputs

* Research Topic
* Research Goal
* Abstract
* Keywords
* Research Area
* Research Methodology
* Literature Review
* Project Context

---

## Outputs

* Recommended Journals
* Relevance Scores
* Matching Criteria
* Recommendation Explanation

---

# 11.6.1 Prompt Strategy

The prompt shall instruct the agent to:

1. Understand the research scope.
2. Identify suitable journal areas.
3. Compare research characteristics with journal scope.
4. Rank suitable journals.
5. Explain recommendation criteria.
6. Report uncertainty where information is incomplete.

---

# 11.6.2 Context Access

The agent may retrieve:

* Research topic.
* Abstract.
* Keywords.
* Methodology.
* Literature review.
* Project context.

---

# 11.6.3 Memory Access

The agent may read:

* Previous journal recommendations.
* Publication preferences.
* Research scope information.

The agent may write:

* Journal recommendations.
* Relevance assessments.
* Recommendation explanations.

---

# 11.6.4 Agentic Behavior

If initial recommendations do not sufficiently match the research scope, the Orchestration Agent may request:

```text
Research Scope Refinement
          ↓
Journal Recommendation
          ↓
Evaluate
          ↓
Additional Recommendation
```

The Journal Recommendation Agent does not independently control this loop.

---

# 11.6.5 Constraints

The agent shall:

* Avoid guaranteeing publication.
* Clearly explain recommendation criteria.
* Avoid unsupported claims regarding journal quality.
* Identify missing publication information.

---

# 11.6.6 Failure Handling

If journal information cannot be retrieved:

* Retry.
* Use available sources.
* Return partial results.
* Inform the Orchestration Agent.

---

# 11.7 Reviewer Simulation Agent

## Layer

Writing & Publication Layer

## Purpose

Simulate peer-review feedback and identify weaknesses in research before publication submission.

---

## Inputs

* Research Manuscript
* Research Goal
* Literature Review
* Methodology
* Results
* Citations
* Project Context
* Previous Reviewer Feedback

---

## Outputs

* Novelty Assessment
* Methodology Assessment
* Writing Assessment
* Citation Assessment
* Overall Score
* Reviewer Comments
* Improvement Suggestions
* Confidence / Evidence Indicators

---

# 11.7.1 Prompt Strategy

The prompt shall instruct the agent to evaluate the research as a critical academic reviewer.

It should examine:

### Novelty

* Contribution
* Originality
* Research-gap alignment

### Methodology

* Methodological soundness
* Experimental design
* Dataset suitability
* Evaluation methodology

### Writing

* Clarity
* Structure
* Academic style
* Technical communication

### Citations

* Completeness
* Relevance
* Consistency

---

# 11.7.2 Context Access

The Reviewer Simulation Agent may retrieve:

* Manuscript.
* Research papers.
* Literature review.
* Research gap report.
* Methodology information.
* Project notes.
* Citations.

---

# 11.7.3 Memory Access

The agent may read:

* Previous reviewer reports.
* Previous manuscript versions.
* Approved research content.

The agent may write:

* Reviewer reports.
* Scores.
* Improvement suggestions.
* Identified weaknesses.

---

# 11.7.4 Agentic Behavior

Reviewer feedback becomes an important **observation** for the Orchestration Agent.

Example:

```text
Reviewer Simulation
        ↓
Methodology Score: Low
        ↓
Critical Issue Detected
        ↓
Orchestrator Evaluation
        ↓
Replan
        ↓
Paper Analysis / Research
        ↓
Academic Writing
        ↓
Reviewer Simulation
```

The Reviewer Simulation Agent therefore participates in iterative research improvement without becoming the workflow controller.

---

# 11.7.5 Constraints

The agent shall:

* Clearly identify simulated feedback as AI-generated.
* Avoid claiming to represent an actual reviewer.
* Base criticisms on available research content.
* Distinguish factual problems from subjective recommendations.
* Avoid inventing methodological details.

---

# 11.7.6 Failure Handling

If reviewer simulation fails:

* Retry with refined context.
* Reduce context if required.
* Return partial evaluation.
* Inform the Orchestration Agent.

---

# 11.8 Writing & Publication Agent Relationship

The agents remain independent and communicate through the Orchestration Agent.

```text
                 Orchestration Agent
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
       Outline        Academic       Citation
        Agent          Writing         Agent
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
      Conference       Journal       Reviewer
      Recommendation  Recommendation  Simulation
```

The Orchestration Agent may choose any appropriate path.

---

# 11.9 Example Adaptive Publication Workflow

A research goal may result in:

```text
Research Goal
     ↓
Literature Review
     ↓
Research Gap
     ↓
Outline Generation
     ↓
Academic Writing
     ↓
Citation Generation
     ↓
Reviewer Simulation
     ↓
Evaluation
     │
     ├── Writing Issue
     │      ↓
     │   Academic Writing Again
     │
     ├── Citation Issue
     │      ↓
     │   Citation Agent Again
     │
     └── Sufficient
            ↓
       Publication Recommendation
            ↓
          Finish
```

The system does not require every project to execute every agent.

---

# 11.10 Parallel Publication Tasks

Independent publication tasks may execute concurrently.

For example:

```text
                    Orchestrator
                         │
             ┌───────────┼───────────┐
             ▼           ▼           ▼
          Citation    Conference    Journal
            Agent       Agent        Agent
             │           │           │
             └───────────┼───────────┘
                         ▼
                     Evaluation
```

Parallel execution reduces unnecessary waiting when the tasks have no dependency relationship.

---

# 11.11 Writing & Publication Layer Shared Contract

All agents in this layer follow:

```text
Task Request
     ↓
Context Retrieval
     ↓
Specialized Processing
     ↓
Tool Usage
     ↓
Output Validation
     ↓
Structured Result
     ↓
Orchestrator Evaluation
```

The agents may provide recommendations about further work, but **only the Orchestration Agent determines the next workflow action**.

---

# 11.12 Writing & Publication Layer Capability Matrix

| Capability                  | Outline | Writing | Citation | Conference | Journal | Reviewer |
| --------------------------- | :-----: | :-----: | :------: | :--------: | :-----: | :------: |
| Context Retrieval           |    ✓    |    ✓    |     ✓    |      ✓     |    ✓    |     ✓    |
| Research Goal Awareness     |    ✓    |    ✓    |     ✓    |      ✓     |    ✓    |     ✓    |
| Specialized Reasoning       |    ✓    |    ✓    |     ✓    |      ✓     |    ✓    |     ✓    |
| Evidence Evaluation         |    ✓    |    ✓    |     ✓    |      ✓     |    ✓    |     ✓    |
| Iterative Execution         |    ✓    |    ✓    |     ✓    |      ✓     |    ✓    |     ✓    |
| Conditional Execution       |    ✓    |    ✓    |     ✓    |      ✓     |    ✓    |     ✓    |
| Parallel Execution          |    —    |    —    |     ✓    |      ✓     |    ✓    |     —    |
| Result Validation           |    ✓    |    ✓    |     ✓    |      ✓     |    ✓    |     ✓    |
| Workflow Replanning         |    —    |    —    |     —    |      —     |    —    |     —    |
| Goal Completion Decision    |    —    |    —    |     —    |      —     |    —    |     —    |
| Autonomous Workflow Control |    —    |    —    |     —    |      —     |    —    |     —    |

The last three responsibilities remain centralized within the **Orchestration Agent**.

---

# 11.13 Writing & Publication Layer Design Principle

The fundamental design rule remains:

> **Writing and publication agents are specialized executors; the Orchestration Agent determines when and why they should execute.**

This ensures that the system remains:

* Modular
* Independently testable
* Reusable
* Context-aware
* Adaptive
* Centrally coordinated

while avoiding multiple competing workflow controllers.

---

# 12. Context Access Model

The Context Access Model defines how AI agents obtain information from the user's research workspace.

The underlying architecture remains unchanged: **AI agents do not directly access the workspace filesystem or databases**. They obtain relevant information through the Platform Layer, primarily through the **Project Context Manager**.

The Version 2.1 update adds workflow-specific context so that the Orchestration Agent and specialized agents can operate using the current state of an autonomous research task.

---

# 12.1 Context Flow

```text id="3y2g6c"
                    AI Agent
                       │
                       ▼
             Context Access Request
                       │
                       ▼
             Project Context Manager
                       │
       ┌───────────────┼────────────────┐
       ▼               ▼                ▼
 Workspace         Vector           Project
  Context          Database          Memory
       │               │                │
       └───────────────┼────────────────┘
                       ▼
                Relevant Context
                       │
                       ▼
                    AI Agent
```

The Context Manager determines which information is relevant to the current task.

---

# 12.2 Types of Context

Agents may receive several categories of context.

## Workspace Context

Includes:

* Workspace metadata
* Project files
* Research documents
* Notes
* Datasets
* Source code
* Generated documents

---

## Research Context

Includes:

* Research topic
* Research objectives
* Research questions
* Paper summaries
* Literature reviews
* Research gaps
* Research findings

---

## Conversation Context

Includes:

* Current user request
* Relevant previous messages
* User instructions
* User feedback

---

## Agent Context

Includes:

* Previous agent outputs
* Agent recommendations
* Evidence
* Confidence information
* Identified issues

---

## Workflow Context

This is particularly important for the new agentic execution model.

It includes:

* Current research goal
* Success criteria
* Current plan
* Current task
* Completed tasks
* Pending tasks
* Current iteration
* Evaluation results
* Unresolved questions
* Current workflow status

---

# 12.3 Context Retrieval Strategy

Agents should not receive the entire workspace by default.

The Project Context Manager retrieves only the information relevant to the current task.

For example:

```text id="v2c3t1"
Research Gap Agent
        │
        ▼
Context Request
        │
        ▼
Project Context Manager
        │
        ├── Literature Reviews
        ├── Paper Analyses
        ├── Research Goal
        └── Previous Gap Reports
        │
        ▼
Relevant Context
```

This reduces:

* Token usage
* Latency
* Irrelevant information
* Context-window pressure

---

# 12.4 Context Priority

When assembling context, the system should prioritize:

1. Current user instruction
2. Current research goal
3. Current workflow state
4. Directly relevant workspace content
5. Previous agent results
6. Historical project memory
7. General contextual information

This ensures that the current objective remains the primary driver of agent execution.

---

# 12.5 Agent-Specific Context

Different agents require different context.

| Agent                     | Primary Context                                                 |
| ------------------------- | --------------------------------------------------------------- |
| Literature Search         | Research goal, topic, keywords, existing literature             |
| Paper Analysis            | Selected papers, metadata, research goal                        |
| Literature Review         | Paper analyses, research papers, research questions             |
| Research Gap              | Literature review, paper analyses, limitations                  |
| Outline Generation        | Research goal, literature review, research gaps                 |
| Academic Writing          | Draft, outline, literature review, research context             |
| Citation                  | Source metadata, document context                               |
| Conference Recommendation | Topic, abstract, keywords, methodology                          |
| Journal Recommendation    | Topic, abstract, keywords, methodology                          |
| Reviewer Simulation       | Manuscript, literature, methodology, citations                  |
| Orchestration             | Goal, success criteria, workflow state, agent outputs, evidence |

---

# 12.6 Context Isolation

Agents should receive only the context necessary for their assigned task.

For example, the Citation Agent does not normally require:

* Entire source code repository
* Complete conversation history
* All research papers

unless those resources are specifically relevant to citation generation.

This follows the principle:

> **Minimum necessary context for maximum task relevance.**

---

# 12.7 Context Updates During Autonomous Execution

The context may change during an autonomous workflow.

Example:

```text id="z9w8q7"
Initial Context
      │
      ▼
Literature Search
      │
      ▼
New Papers
      │
      ▼
Context Updated
      │
      ▼
Paper Analysis
      │
      ▼
New Findings
      │
      ▼
Context Updated
      │
      ▼
Research Gap
```

Each meaningful agent result can therefore enrich the context available to subsequent agents.

---

# 12.8 Context and Replanning

When the Orchestration Agent replans a workflow, the context package may also change.

Example:

```text id="2w1k8f"
Initial Plan
     │
     ▼
Research Gap
     │
     ▼
Evidence Insufficient
     │
     ▼
Replan
     │
     ▼
New Context Requirement
     │
     ▼
Additional Literature
     │
     ▼
Updated Context
```

The new plan should therefore be able to request context that was not required by the original plan.

---

# 13. Shared Memory Architecture

The Shared Memory Architecture allows agents to retain and access relevant information throughout the research lifecycle.

The architecture continues to use the existing Platform Layer memory services.

The new requirement is that **workflow state and intermediate agent results become first-class memory objects** during autonomous execution.

---

# 13.1 Memory Types

The system maintains several types of memory.

### Short-Term Memory

Contains information required for the current task.

Examples:

* Current prompt
* Current context
* Current agent output

---

### Workflow Memory

Contains information about the current autonomous workflow.

Examples:

* Research goal
* Success criteria
* Current plan
* Completed tasks
* Pending tasks
* Evaluation results
* Current iteration
* Unresolved questions

---

### Project Memory

Contains long-term information about the research project.

Examples:

* Research topic
* Important findings
* Literature summaries
* Research gaps
* Approved research decisions
* Important project notes

---

### Conversation Memory

Contains:

* User requests
* Relevant conversation history
* User feedback
* Previous interactions

---

# 13.2 Memory Flow

```text id="2lq7d5"
Agent Execution
      │
      ▼
Agent Result
      │
      ▼
Result Validation
      │
      ▼
Workflow Memory
      │
      ├──────────► Project Memory
      │
      └──────────► Context Retrieval
                         │
                         ▼
                   Next Agent
```

---

# 13.3 Workflow Memory

Workflow Memory is central to the adaptive execution model.

It records:

```text id="3y8kqf"
Workflow ID
Research Goal
Success Criteria
Current Plan
Current Task
Completed Tasks
Pending Tasks
Agent Outputs
Evidence
Evaluation Results
Unresolved Questions
Current Iteration
Confidence
Status
```

This allows the Orchestration Agent to understand what has already happened and what still needs to be accomplished.

---

# 13.4 Memory Write Rules

Agents may write task-specific information through the Platform Layer.

The system should store:

* Important findings
* Structured outputs
* Evidence
* Research summaries
* Workflow observations
* Evaluation results

Not every intermediate LLM token or internal reasoning step needs to be persisted.

Only useful, structured information should become persistent memory.

---

# 13.5 Memory Read Rules

Agents may read memory relevant to their assigned task.

The Orchestration Agent may access:

* Previous agent outputs
* Workflow state
* Evidence
* Research findings
* Evaluation results

Specialized agents receive only the memory required for their current task.

---

# 13.6 Memory Consistency

The Platform Layer is responsible for maintaining consistent memory.

Agents should not independently maintain conflicting versions of:

* Research goals
* Workspace metadata
* Workflow status
* Persistent project information

The Orchestration Agent acts on the current workflow state provided by the Platform Layer.

---

# 14. Agent Communication Protocol

The Agent Communication Protocol defines how agents exchange task requests and results.

The architecture remains centralized:

```text id="2f4z6a"
Specialized Agent
       │
       ▼
Orchestration Agent
       │
       ▼
Next Specialized Agent
```

Specialized agents do **not directly invoke one another**.

---

# 14.1 Agent Request

An agent task request should conceptually contain:

```text id="1m2k3p"
AgentRequest

task_id
workflow_id
workspace_id

research_goal
current_objective

task
context

previous_results
relevant_evidence

constraints
expected_output

priority
```

---

# 14.2 Agent Response

The agent returns:

```text id="8p4x7n"
AgentResponse

task_id
status

result
evidence
sources

confidence

issues
missing_information

recommendations

execution_metadata
```

---

# 14.3 Execution Status

An agent response may indicate:

```text id="2x7m5k"
SUCCESS
PARTIAL
INSUFFICIENT_EVIDENCE
FAILED
```

The status is interpreted by the Orchestration Agent.

For example:

```text id="v9z1qp"
INSUFFICIENT_EVIDENCE
        │
        ▼
Orchestrator
        │
        ▼
Replan
```

---

# 14.4 Agent Recommendations

Specialized agents may provide recommendations.

For example:

```text id="9s3h7w"
Recommendation:
Perform additional literature search.
```

However, recommendations are **not commands**.

The Orchestration Agent decides whether to follow them.

This distinction is important because it keeps workflow control centralized.

---

# 14.5 Evidence Representation

When applicable, an agent response should associate important claims with evidence.

Conceptually:

```text id="5r7n2m"
Claim
 │
 ├── Source
 ├── Supporting Evidence
 └── Confidence
```

This supports:

* Explainability
* Research traceability
* Result evaluation
* Researcher verification

---

# 14.6 Agent Communication Example

```text id="7h2q9m"
Orchestrator
     │
     │ Task: Analyze selected papers
     ▼
Paper Analysis Agent
     │
     │ Result:
     │ 5 papers analyzed
     │ 3 common limitations
     │ Evidence: Moderate
     ▼
Orchestrator
     │
     │ Evaluate
     ▼
Evidence insufficient
     │
     ▼
Replan
     │
     ▼
Literature Search Agent
```

The agent communication therefore becomes part of the adaptive control loop.

---

# 14.7 No Direct Agent-to-Agent Communication

The following pattern is not permitted:

```text id="3g9x8v"
Literature Search
        │
        ▼
Paper Analysis
        │
        ▼
Research Gap
```

if the agents themselves are responsible for deciding the transitions.

Instead:

```text id="q6m1za"
Literature Search
        │
        ▼
Orchestrator
        │
        ▼
Paper Analysis
        │
        ▼
Orchestrator
        │
        ▼
Research Gap
```

This keeps workflow decisions centralized.

---

# 14.8 Communication and Replanning

The Orchestration Agent may use agent responses to modify the workflow.

Example:

```text id="p8n4y2"
Agent Response
      │
      ▼
Evaluate
      │
 ┌────┴─────┐
 ▼          ▼
Sufficient  Insufficient
 │              │
 ▼              ▼
Continue       Replan
                  │
                  ▼
             New Agent Request
```

This is the primary mechanism through which specialized agents influence the future workflow without becoming workflow controllers themselves.

---

# 14.9 Workflow State Persistence

Every meaningful agent execution should update the workflow state.

Conceptually:

```text id="b7w5k3"
Before Execution
       │
       ▼
Current State
       │
       ▼
Agent Execution
       │
       ▼
Agent Result
       │
       ▼
Evaluation
       │
       ▼
Updated State
       │
       ▼
Next Action
```

This ensures that if execution is interrupted, the system retains enough information to understand the current state.

---

# 14.10 Context + Memory + Communication

These three mechanisms work together:

```text id="v5x2qa"
                 Orchestrator
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
       Context      Memory    Communication
          │           │           │
          └───────────┼───────────┘
                      ▼
                 Agent Task
                      │
                      ▼
                 Agent Result
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
       Context      Memory    Evaluation
                      │           │
                      └─────┬─────┘
                            ▼
                         Replan
```

This forms the information backbone of the agentic system.

---

# 14.11 Design Principle

The architecture follows:

> **Context provides knowledge, memory provides continuity, communication provides coordination, and the Orchestration Agent provides decision-making.**

This keeps the responsibilities clearly separated.

---

# 15. Failure Recovery

The AI system must handle agent and workflow failures without crashing the application or losing the current research state.

The Version 2.1 update extends failure recovery to support **adaptive recovery and workflow replanning**.

The Orchestration Agent is responsible for deciding how the system should respond to an agent failure.

---

# 15.1 Failure Categories

The system recognizes the following failure categories:

1. Agent Failure
2. Tool/API Failure
3. Context Retrieval Failure
4. Invalid Agent Output
5. Insufficient Evidence
6. Workflow Timeout
7. Resource Limit
8. User Cancellation
9. Unrecoverable Workflow Failure

---

# 15.2 Agent Failure

An agent may fail because of:

* LLM failure
* Invalid input
* Context problems
* Tool failure
* Processing errors
* Unexpected output

The recovery flow is:

```text id="1w5q6p"
Agent Failure
     │
     ▼
Failure Classification
     │
     ▼
Retry?
  /    \
Yes     No
 │       │
 ▼       ▼
Retry   Replan
          │
     ┌────┴────┐
     ▼         ▼
Alternative   User
Action       Intervention
```

The Orchestration Agent determines whether retrying is appropriate.

---

# 15.3 Retry Strategy

Retries should not blindly repeat the exact same request.

The system may modify:

* Context
* Prompt parameters
* Search query
* Input scope
* Selected tool
* Execution strategy

Example:

```text id="z2j5s7"
First Attempt
     ↓
Paper Analysis
     ↓
Failure
     ↓
Retry with Reduced Context
     ↓
Success
```

---

# 15.4 Alternative Agent Strategy

When appropriate, the Orchestration Agent may select an alternative strategy.

For example:

```text id="8h3m1q"
Academic API Failure
       │
       ▼
Primary Search Source
       │
       X
       │
       ▼
Alternative Academic Source
       │
       ▼
Continue
```

The alternative must still satisfy the original task requirements.

---

# 15.5 Insufficient Evidence

Insufficient evidence is **not necessarily an agent failure**.

For example:

```text id="5q8z2m"
Research Gap Agent
       │
       ▼
Candidate Gap Found
       │
       ▼
Evidence Insufficient
       │
       ▼
Orchestrator
       │
       ▼
Replan
```

The Orchestration Agent may request:

* Additional literature.
* Additional paper analysis.
* A refined search.
* Additional context.
* Another evaluation.

---

# 15.6 Context Retrieval Failure

If required context cannot be retrieved:

```text id="6x9p3a"
Context Request
      │
      ▼
Retrieval Failure
      │
      ▼
Retry
      │
 ┌────┴────┐
 ▼         ▼
Success   Failure
 │          │
 ▼          ▼
Continue   Replan /
           User
```

The system should not fabricate missing project context.

---

# 15.7 Invalid Agent Output

All agent outputs should undergo structural validation.

If an output is invalid:

1. Validate the response.
2. Identify missing fields.
3. Request corrected output.
4. Retry if appropriate.
5. Replan if correction fails.

Example:

```text id="7b2k9c"
Agent Response
      │
      ▼
Output Validation
      │
      ▼
Invalid
      │
      ▼
Correction Request
      │
      ▼
Valid Output
```

---

# 15.8 External API Failure

External services may fail because of:

* Network problems.
* API limits.
* Service downtime.
* Invalid requests.
* Authentication errors.

The system should:

* Retry where appropriate.
* Apply backoff.
* Use alternative supported sources where possible.
* Return partial results.
* Inform the Orchestration Agent.

---

# 15.9 Workflow Timeout

If the autonomous workflow exceeds its configured execution limit:

```text id="k3q8s1"
Workflow Running
      │
      ▼
Execution Limit Reached
      │
      ▼
Stop New Tasks
      │
      ▼
Save Workflow State
      │
      ▼
Generate Partial Result
      │
      ▼
Inform User
```

The system should preserve:

* Completed tasks.
* Agent outputs.
* Evidence.
* Evaluation results.
* Current plan.
* Remaining tasks.

---

# 15.10 Resource Limit

Resource limits may include:

* Maximum LLM calls.
* Maximum API calls.
* Maximum workflow iterations.
* Maximum execution time.

When a limit is reached, the Orchestration Agent must stop further autonomous execution and either:

* Return a partial result.
* Request user intervention.
* Terminate the workflow.

---

# 15.11 User Cancellation

If the user cancels execution:

* No new agents should be started.
* Current safe operations should be completed.
* Workflow state should be persisted.
* Completed outputs should be retained.
* Workflow status should become `CANCELLED`.

---

# 15.12 Unrecoverable Failure

If the workflow cannot continue:

```text id="5z7x2n"
Unrecoverable Failure
        │
        ▼
Save State
        │
        ▼
Preserve Partial Results
        │
        ▼
Explain Failure
        │
        ▼
Return to User
```

The system should clearly communicate:

* What succeeded.
* What failed.
* What information is missing.
* Whether the workflow can be resumed.

---

# 16. Agent Execution Lifecycle

All agents operate within a standardized lifecycle.

The lifecycle now explicitly includes **observation and evaluation**.

```text id="7y4n2p"
              Task Received
                   │
                   ▼
             Validate Input
                   │
                   ▼
             Retrieve Context
                   │
                   ▼
             Prepare Prompt
                   │
                   ▼
              Execute Task
                   │
                   ▼
              Use Tools
                   │
                   ▼
             Generate Output
                   │
                   ▼
            Validate Output
                   │
                   ▼
             Return Result
                   │
                   ▼
          Orchestrator Observes
                   │
                   ▼
             Evaluate Result
                   │
             ┌─────┴─────┐
             ▼           ▼
          Continue     Replan
```

---

# 16.1 Phase 1 — Task Reception

The agent receives a standardized task request from the Orchestration Agent.

---

# 16.2 Phase 2 — Input Validation

The agent validates:

* Required inputs.
* Task parameters.
* Context availability.
* Expected output format.

---

# 16.3 Phase 3 — Context Retrieval

The agent retrieves relevant context through the Project Context Manager.

---

# 16.4 Phase 4 — Prompt Preparation

The agent constructs its task-specific prompt using:

* System instructions.
* Agent role.
* Current objective.
* Relevant context.
* User instructions.
* Constraints.
* Expected output format.

---

# 16.5 Phase 5 — Task Execution

The agent performs its specialized reasoning and invokes permitted tools.

---

# 16.6 Phase 6 — Output Generation

The agent generates a structured result.

---

# 16.7 Phase 7 — Output Validation

The result is checked for:

* Required fields.
* Structural correctness.
* Missing information.
* Evidence where required.
* Invalid output.

---

# 16.8 Phase 8 — Result Return

The agent returns the result to the Orchestration Agent.

---

# 16.9 Phase 9 — Observation

The Orchestration Agent records:

* Result.
* Evidence.
* Confidence.
* Issues.
* Recommendations.
* Execution metadata.

---

# 16.10 Phase 10 — Evaluation

The Orchestration Agent evaluates:

* Relevance.
* Completeness.
* Evidence.
* Quality.
* Progress toward the research goal.

---

# 16.11 Phase 11 — Next Action

The Orchestration Agent determines whether to:

* Continue.
* Execute another agent.
* Repeat the current agent.
* Skip a task.
* Replan.
* Ask the user.
* Finish.

---

# 17. Overall Agent Capability Matrix

The following matrix summarizes the capabilities of all agents.

| Agent                     | Goal Awareness | Context | Memory |        Tools        | Iterative | Conditional | Replanning | Workflow Control |
| ------------------------- | :------------: | :-----: | :----: | :-----------------: | :-------: | :---------: | :--------: | :--------------: |
| **Orchestration**         |        ✓       |    ✓    |    ✓   |          ✓          |     ✓     |      ✓      |      ✓     |         ✓        |
| Literature Search         |        ✓       |    ✓    |    ✓   |    Academic APIs    |     ✓     |      ✓      |      —     |         —        |
| Paper Analysis            |        ✓       |    ✓    |    ✓   |     LLM / Parser    |     ✓     |      ✓      |      —     |         —        |
| Literature Review         |        ✓       |    ✓    |    ✓   |         LLM         |     ✓     |      ✓      |      —     |         —        |
| Research Gap              |        ✓       |    ✓    |    ✓   |         LLM         |     ✓     |      ✓      |      —     |         —        |
| Outline Generation        |        ✓       |    ✓    |    ✓   |         LLM         |     ✓     |      ✓      |      —     |         —        |
| Academic Writing          |        ✓       |    ✓    |    ✓   |         LLM         |     ✓     |      ✓      |      —     |         —        |
| Citation                  |        ✓       |    ✓    |    ✓   |    CrossRef / LLM   |     ✓     |      ✓      |      —     |         —        |
| Conference Recommendation |        ✓       |    ✓    |    ✓   | Academic APIs / LLM |     ✓     |      ✓      |      —     |         —        |
| Journal Recommendation    |        ✓       |    ✓    |    ✓   | Academic APIs / LLM |     ✓     |      ✓      |      —     |         —        |
| Reviewer Simulation       |        ✓       |    ✓    |    ✓   |         LLM         |     ✓     |      ✓      |      —     |         —        |

### Important distinction

Only the **Orchestration Agent** has:

* Workflow control.
* Dynamic replanning.
* Goal completion authority.

The other agents may provide recommendations, but they do not control the overall workflow.

---

# 18. AI Layer Design Principles

The AI Layer follows the following principles.

---

## 18.1 Single Responsibility

Each specialized agent has one primary responsibility.

Examples:

* Search Agent → Literature Search
* Analysis Agent → Paper Analysis
* Gap Agent → Research Gap Identification
* Writing Agent → Academic Writing

---

## 18.2 Centralized Workflow Control

Only the Orchestration Agent controls the overall workflow.

This prevents competing planning systems.

---

## 18.3 Goal-Driven Execution

The workflow is driven by the user's objective rather than a fixed sequence.

---

## 18.4 Adaptive Planning

The initial plan can change based on intermediate results.

---

## 18.5 Evidence-Based Decisions

Research decisions should use available evidence.

---

## 18.6 Context-Aware Reasoning

Agents should use relevant project context whenever available.

---

## 18.7 Controlled Autonomy

Autonomous execution must operate within defined limits.

---

## 18.8 Human Oversight

Researchers retain control over final academic content and important decisions.

---

## 18.9 Explainability

Important outputs should provide:

* Sources.
* Evidence.
* Confidence.
* Relevant workflow information.

---

## 18.10 Failure Isolation

Failure of one agent should not crash the entire system.

---

## 18.11 Modular Design

New agents can be introduced without redesigning the existing agent architecture.

---

## 18.12 No Direct Agent-to-Agent Control

Specialized agents communicate through the Orchestration Agent.

---

# 19. Future Extensibility

The AI architecture should allow additional specialized agents to be added in future versions.

Potential future agents include:

* Dataset Analysis Agent
* Statistical Analysis Agent
* Experiment Planning Agent
* Code Review Agent
* Research Ethics Agent
* LaTeX Agent
* Patent Search Agent
* Plagiarism Detection Agent
* Research Proposal Agent
* Grant Recommendation Agent

A new agent should implement the standard agent interface:

```text id="6r3z1n"
Agent
 │
 ├── Purpose
 ├── Inputs
 ├── Outputs
 ├── Prompt Strategy
 ├── Tools
 ├── Memory Access
 ├── Context Access
 ├── Constraints
 └── Failure Handling
```

The Orchestration Agent can then discover the new capability through the Agent Registry.

---

# 19.1 Agent Registry

The Agent Registry maintains information about available agents.

Conceptually:

```text id="x4m8p2"
Agent Registry

Agent Name
Agent Type
Capabilities
Supported Inputs
Supported Outputs
Available Tools
Status
Version
```

The Orchestration Agent uses this registry when determining which agent can satisfy a particular task.

---

# 19.2 Adding a New Agent

Adding a new agent should require:

1. Implement the standard interface.
2. Register the agent.
3. Define capabilities.
4. Define permitted tools.
5. Define context requirements.
6. Define output schema.
7. Define failure handling.
8. Test the agent independently.

No change should be required to the fundamental Five-Layer architecture.

---

# 19.3 Agent Versioning

Agents should support versioning.

Example:

```text id="y7k2p4"
LiteratureSearchAgent v1.0
LiteratureSearchAgent v1.1
```

The Agent Registry can determine which version is active.

This supports controlled evolution of the AI system.

---

# 20. Document Summary

The AI Agent Specification defines the complete intelligent behavior of the Agentic AI Research Assistant.

The system consists of:

```text id="8t2p5n"
                         AI Layer
                            │
             ┌──────────────┴──────────────┐
             ▼                             ▼
       Coordinator Layer             Specialized Layers
             │                             │
             ▼                     ┌───────┴───────┐
    Orchestration Agent             ▼               ▼
                               Knowledge       Writing &
                                 Layer         Publication
                                   │               │
                              4 Agents          6 Agents
```

The system's agentic execution model is:

```text id="2g6m9x"
                    User Goal
                        │
                        ▼
                Goal Understanding
                        │
                        ▼
                 Success Criteria
                        │
                        ▼
                     Planning
                        │
                        ▼
                  Agent Selection
                        │
                        ▼
                     Execution
                        │
                        ▼
                    Observation
                        │
                        ▼
                    Evaluation
                        │
                 ┌──────┴──────┐
                 ▼             ▼
             Satisfied      Unsatisfied
                 │             │
                 ▼             ▼
              Finish         Replan
                               │
                               ▼
                        Agent Selection
                               │
                               └──────► Execution
```

This design allows the system to:

* Understand high-level research objectives.
* Create an initial plan.
* Select specialized agents dynamically.
* Execute tasks sequentially or in parallel.
* Observe intermediate results.
* Evaluate evidence and progress.
* Repeat agents when necessary.
* Skip unnecessary tasks.
* Introduce new tasks.
* Dynamically replan.
* Detect goal completion.
* Recover from failures.
* Request user intervention.
* Maintain workflow state.
* Preserve researcher control.

---

# AAS Version 2.1 — Final Agent Inventory

| Layer                     | Agent                           | Primary Responsibility                                             |
| ------------------------- | ------------------------------- | ------------------------------------------------------------------ |
| **Coordinator**           | Orchestration Agent             | Goal management, planning, agent selection, evaluation, replanning |
| **Knowledge**             | Literature Search Agent         | Academic literature discovery                                      |
| **Knowledge**             | Paper Analysis Agent            | Research paper analysis                                            |
| **Knowledge**             | Literature Review Agent         | Literature synthesis                                               |
| **Knowledge**             | Research Gap Agent              | Research gap identification                                        |
| **Writing & Publication** | Outline Generation Agent        | Research structure                                                 |
| **Writing & Publication** | Academic Writing Agent          | Academic writing assistance                                        |
| **Writing & Publication** | Citation Agent                  | Citation generation                                                |
| **Writing & Publication** | Conference Recommendation Agent | Conference recommendations                                         |
| **Writing & Publication** | Journal Recommendation Agent    | Journal recommendations                                            |
| **Writing & Publication** | Reviewer Simulation Agent       | Pre-submission review                                              |

**Total: 11 AI agents**

---

# AAS Version 2.1 — Final Status

| Area                    | Status |
| ----------------------- | ------ |
| Agent Responsibilities  | ✅      |
| Agent Inputs            | ✅      |
| Agent Outputs           | ✅      |
| Prompt Strategy         | ✅      |
| Tool Access             | ✅      |
| Context Access          | ✅      |
| Memory Access           | ✅      |
| Constraints             | ✅      |
| Failure Handling        | ✅      |
| Communication Protocol  | ✅      |
| Goal-Driven Execution   | ✅      |
| Dynamic Agent Selection | ✅      |
| Intermediate Evaluation | ✅      |
| Dynamic Replanning      | ✅      |
| Iterative Execution     | ✅      |
| Conditional Execution   | ✅      |
| Parallel Execution      | ✅      |
| Controlled Autonomy     | ✅      |
| User Intervention       | ✅      |
| Workflow State          | ✅      |
| Agent Registry          | ✅      |
| Future Extensibility    | ✅      |

---

# AAS v2.1 Complete

The AAS is now aligned with:

**PRD v1.1 → FSD v1.1 → AAS v2.1**

without changing the underlying architecture or replacing any of the existing agents.

The key architectural principle remains:

> **One Orchestration Agent controls the workflow; specialized agents perform specialized tasks.**

And the key behavioral principle is:

> **The system does not blindly follow a predefined sequence. It continuously evaluates progress toward the research goal and can adapt its next action accordingly.**
