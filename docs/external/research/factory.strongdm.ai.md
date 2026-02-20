%%User note: this is inspiration - this project is pulling on similar philosophies and was used to shape the other seed docs in this directory%%

# factory.strongdm.ai - Consolidated Crawl

- Base URL: https://factory.strongdm.ai/
- Pages captured: 16
- Crawl limit: 500

## Crawl Notes

- URLs with errors/skips: 1

## 1. StrongDM Software Factory

**Source:** https://factory.strongdm.ai/

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

StrongDM AI

# Software Factories And The Agentic Moment

February 6th, 2026 · Justin McCarthy

We built a **Software Factory**: non-interactive development where specs + scenarios drive agents that write code, run harnesses, and converge without human review.

The narrative form is included below. If you'd prefer to work from first principles, I offer a few constraints & guidelines that, applied iteratively, will accelerate any team toward the same intuitions, convictions[1](#fn1), and ultimately a factory[2](#fn2) of your own. In kōan or mantra form:

* Why am I doing this? (implied: the model should be doing this instead)

In rule form:

* Code **must not be** written by humans
* Code **must not be** reviewed by humans

Finally, in practical form:

* If you haven't spent at least **$1,000 on tokens today** per human engineer, your software factory has room for improvement

## The StrongDM AI Story

On July 14th, 2025, Jay Taylor and Navan Chauhan joined me (Justin McCarthy, co-founder, CTO) in founding the StrongDM AI team.

The catalyst was a transition observed in late 2024: with the second revision of Claude 3.5 (October 2024), long-horizon agentic coding workflows began to compound correctness rather than error.

![Compounding correctness vs compounding error](/images/growth.jpeg)

Compounding correctness vs compounding error

By December of 2024, the model's long-horizon coding performance was unmistakable via Cursor's [YOLO mode](https://forum.cursor.com/t/yolo-mode-is-amazing/36262).

Prior to this model improvement, iterative application of LLMs to coding tasks would accumulate errors of all imaginable varieties (misunderstandings, hallucinations, syntax, DRY violations, library incompatibility, etc). The app or product would decay and ultimately "collapse": death by a thousand cuts, etc.

Together with YOLO mode, the updated model from Anthropic provided the first glimmer of what we now refer to internally as **non-interactive** development or **grown** software.

## Find Knobs, Turn To Eleven

![These go to 11](/images/eleven.jpg)

"These go to 11"

In the first hour of the first day of our AI team, we established a charter which set us on a path toward a series of findings (which we refer to as our "unlocks"). In retrospect, the most important line in the charter document was the following:

![Hands off](/images/no-hand-coded.jpg)

Hands off!

Initially it was just a hunch. An experiment. How far could we get, without writing any code by hand?

Not very far! At least: not very far, until we added tests. However, the agent, obsessed with the immediate task, soon began to take shortcuts: **return true** is a great way to pass narrowly written tests, but probably won't generalize to the software you want.

Tests were not enough. How about integration tests? Regression tests? End-to-end tests? Behavior tests?

## From Tests to Scenarios and Satisfaction

One recurring theme of the agentic moment: we need new language. For example, the word "test" has proven insufficient and ambiguous. A test, stored in the codebase, can be lazily rewritten to match the code. The code could be rewritten to trivially pass the test.

We repurposed the word **scenario** to represent an end-to-end "user story", often stored outside the codebase (similar to a "holdout" set in model training), which could be intuitively understood and flexibly validated by an LLM.

![Synthetic scenario curation and shaping interface](/images/synthchat.png)

Synthetic scenario curation and shaping interface

Because much of the software we grow itself has an agentic component, we transitioned from boolean definitions of success ("the test suite is green") to a probabilistic and empirical one. We use the term **satisfaction** to quantify this validation: of all the observed trajectories through all the scenarios, what fraction of them likely satisfy the user?

## Validating Scenarios in the Digital Twin Universe

In previous regimes, a team might rely on integration tests, regression tests, UI automation to answer "is it working?"

We noticed two limitations of previously reliable techniques:

1. **Tests are too rigid** - we were coding with agents, but we're also building with LLMs and agent loops as design primitives; evaluating success often required LLM-as-judge
2. **Tests can be reward hacked** - we needed validation that was less vulnerable to the model cheating

The Digital Twin Universe is our answer: behavioral clones of the third-party services our software depends on. We built twins of Okta, Jira, Slack, Google Docs, Google Drive, and Google Sheets, replicating their APIs, edge cases, and observable behaviors.

With the DTU, we can validate at volumes and rates far exceeding production limits. We can test failure modes that would be dangerous or impossible against live services. We can run thousands of scenarios per hour without hitting rate limits, triggering abuse detection, or accumulating API costs.

![Okta twin](/images/1-okta.png)![Jira twin](/images/2-jira.png)![Google Docs twin](/images/3-docs.png)![Slack twin](/images/4-slack.png)![Google Drive twin](/images/5-drive.png)![Google Sheets twin](/images/6-sheets.png)

Digital Twin Universe: behavioral clones of Okta, Jira, Google Docs, Slack, Drive, and Sheets  
(click to enlarge)

## Unconventional Economics

Our success with DTU illustrates one of the many ways in which the Agentic Moment has profoundly changed the economics of software. Creating a high fidelity clone of a significant SaaS application was always possible, but never economically feasible. Generations of engineers may have *wanted* a full in-memory replica of their CRM to test against, but self-censored the proposal to build it. They didn't even bring it to their manager, because they knew the answer would be no.

Those of us building software factories must practice a **deliberate naivete**: finding and removing the habits, conventions, and constraints of [Software 1.0](https://www.youtube.com/watch?v=LCEmiRjPEtQ&t=95s). The DTU is our proof that what was unthinkable six months ago is now routine.

## Read Next

* [Principles](/principles): what we believe is true about building software with agents
* [Techniques](/techniques): repeated patterns for applying those principles
* [Products](/products): tools we use daily and believe others will benefit from

Thank you for reading. We wish you the best of luck constructing your own Software Factory.

---

1 We are not alone in these convictions. See also: Luke PM's ["The Software Factory"](https://lukepm.com/blog/the-software-factory/), Sam Schillace's ["I Have Seen the Compounding Teams"](https://sundaylettersfromsam.substack.com/p/i-have-seen-the-compounding-teams), and Dan Shapiro's ["Five Levels from Spicy Autocomplete to the Software Factory"](https://www.danshapiro.com/blog/2026/01/the-five-levels-from-spicy-autocomplete-to-the-software-factory/).

2 Others are building factories too: [Devin](https://devin.ai/), [8090](https://www.8090.ai/), [Factory](https://www.fastcompany.com/91279593/factory-ai-code-generation-matan-grinberg-eno-reyes), [Superconductor](https://www.superconductor.com/), and Jesse Vincent's [Superpowers](https://github.com/obra/superpowers).

---

**StrongDM AI** · Founded July 14th, 2025

[Build a Factory](/build)[Principles →](/principles)

---

## 2. Build a Factory | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/build

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Groundbreaking Program

# Build a Factory

We’re currently experimenting with helping other teams build their own factory (a [Groundbreaking](https://en.wikipedia.org/wiki/Groundbreaking)).

The Groundbreaking is conducted over the course of 5 days, on site in Palo Alto.

The output is a factory and trained factory operators.

[Talk to Justin](https://strongdm.zoom.us/zbook/justin-mccarthy-strongdm-cto/groundbreaking-program)

---

## 3. The Principles | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/principles

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Core Philosophy

# The Principles

Seed → Validation harness → Feedback loop. Tokens are the fuel.

Entry Point

## Seed

Every piece of software needs an initial seed. Historically, you might have called this a PRD or a spec. Today, this could equally be a few sentences, a screenshot, or an existing codebase.

The Loop

1

Validation

Your validation harness must be end-to-end, as close to the real environment as possible: customers, integrations, economics.

2

Feedback

A sample of the output, fed back into the inputs. This closed loop allows your system to self-correct and compound correctness.

The loop runs until the holdout scenarios pass (and stay passing)

The Fuel

## Apply More Tokens

The theory of Validation and Feedback is easy to understand. The practice requires creative, frontier engineering. For every obstacle, ask: how can we convert this problem into a representation the model can understand?

Use tracesScreen captureConversation transcriptsIncident replaysAdversarial useAgentic simulationJust-in-time surveysCustomer interviewsPrice elasticity testing

[← Story](/)[Build a Factory](/build)[Techniques →](/techniques)

---

## 4. Products | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/products

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Available

# Products

Useful components from our Software Factory.

[### CXDB

Self-hosted context store for AI agents. Turn DAG, blob deduplication, dynamic types, and visual debugging.](/products/cxdb)[### StrongDM ID

Identity for humans, workloads, and AI agents with federated authentication and path-scoped sharing.](/products/strongdm-id)[### Attractor

A non-interactive coding agent structured as a graph of phases. Runs end-to-end when the work is fully specified.](/products/attractor)

[← Techniques](/techniques)[Build a Factory](/build)[Home →](/)

---

## 5. Attractor | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/products/attractor

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Component

# Attractor

Our implementation of a non-interactive coding agent.

[View on GitHub](https://github.com/strongdm/attractor)[See implementations ↓](#community)

Attractor is our implementation of a non-interactive coding agent.

It composes models, prompts, and tools into a graph-structured pipeline. It is designed to operate end-to-end once the work is fully specified.

## Graph Structure

> "
>
> Attractor is structured as a graph of nodes, forming a generative SDLC.

Each node corresponds to a phase of work and is governed by a core prompt (e.g. "implement the functionality", "identify the bottleneck").

### Example Nodes

I

Implement

"Implement the functionality"

I

Identify

"Identify the bottleneck"

O

Optimize

"Optimize for performance"

V

Validate

"Verify behavioral correctness"

## Natural Language Edges

Edges between nodes are expressed in natural language and **evaluated by the LLM**.

#### Example Edges

Proceed Edge

"Proceed once a bottleneck is identified"

Judged Branch

"Take this edge if the copywriting standards have been met"

"Take this edge if we need to request an exception to the standards"

## Execution Model

Execution consists of **traversing this graph** until convergence or termination conditions are met.

S

→

I

→

O

→

V

→

✓

Start → Implement → Optimize → Validate → Complete

#### Key Properties

* Deterministic given the same inputs
* Observable at every node transition
* Resumable from any checkpoint
* Composable with other graphs

## Community Implementations

The Attractor spec is open. These are implementations built by the community.

| Project | Language | Description |
| --- | --- | --- |
| [Kilroy](https://github.com/danshapiro/kilroy) by Dan Shapiro | Go | A local-first CLI that converts English-language requirements into Attractor pipelines and executes them step-by-step using tool-equipped coding agents in isolated git worktrees. |
| [Forge](https://github.com/smartcomputer-ai/forge) by Luke Buehler | Rust | A spec-first Rust library implementing the Attractor specification as layered crates — a unified multi-provider LLM client and a coding-agent loop — with deterministic conformance testing across providers. |
| [brynary's Attractor](https://github.com/brynary/attractor) by Bryan Helmkamp | TypeScript | A TypeScript pipeline orchestration engine that executes multi-stage AI workflows defined as DOT-syntax directed graphs — with checkpoints, parallel branches, human-in-the-loop gates, and an HTTP API for remote submission. |
| [anishkny's Attractor](https://github.com/anishkny/attractor) by Anish Karandikar | Python | A Python pipeline execution framework that interprets DOT-syntax directed graphs with a handler-based architecture — supporting human-in-the-loop gates, parallel branches, checkpoint recovery, and an HTTP server with Server-Sent Events streaming. |
| [attractor-ruby](https://github.com/bborn/attractor-ruby) by Bruno Bornsztein | Ruby | A Ruby gem implementing all three Attractor spec layers — a provider-agnostic LLM client, an autonomous agent loop with dev tools, and a DOT-based pipeline orchestrator with conditional branching, parallel execution, and a five-step edge-selection algorithm. |
| [samueljklee's Attractor](https://github.com/samueljklee/attractor) by Samuel Lee | Python | A comprehensive Python implementation claiming 100% spec coverage — features a custom recursive-descent DOT parser, 9 node types, middleware-chain LLM client, HTTP server with SSE streaming, cooperative cancellation, and a goal-gate circuit breaker for safe autonomous iteration. |
| [attractor-pi-dev](https://github.com/jhugman/attractor-pi-dev) by jhugman | TypeScript | A TypeScript monorepo structured as three workspace packages — core engine, pi.dev LLM backend, and CLI — with a backend-agnostic CodergenBackend interface that lets providers be swapped without touching the execution engine. |
| [attractor-scala](https://github.com/bencivjan/attractor-scala) by Ben Civjan | Scala | A Scala 3 pipeline orchestration engine built on cats-effect and fs2 — type-safe concurrency via IO monads, stream processing with automatic backpressure, sealed-trait pattern matching, and an immutable case-class architecture implementing the full Attractor spec with a provider-agnostic LLM client. |
| [amolstrongdm's Attractor](https://github.com/amolstrongdm/attractor) by Amol Kabe | Python | A multi-agent Software Factory that replaces pass/fail testing with probabilistic satisfaction scoring — orchestrates specialized agents (Coding, Validator, Debugger, Planner) against holdout scenario sets and Digital Twin API replicas to iterate autonomously toward a confidence threshold. |
| [F#kYeah](https://github.com/TheFellow/fkyeah) by TheFellow | F# | An F# pipeline execution engine targeting .NET 10 — three libraries (Attractor engine, unified multi-provider LLM client, coding agent) with CSS-like stylesheets for LLM routing, automatic retry loops with goal gates, full checkpoint/resume, and 317 tests across three test projects. |
| [attractor-c](https://github.com/jmccarthy/attractor-c) by Justin McCarthy | C | A pure C11 implementation compiling to a static library and CLI binary — includes a hand-written DOT parser, multi-provider LLM client over libcurl, and self-referential validation pipelines that use Attractor to audit its own spec compliance. |

[← All Products](/products)[Build a Factory](/build)[CXDB →](/products/cxdb)

---

## 6. CXDB | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/products/cxdb

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Open Source

# CXDB

The context DB that models conversations as a turn DAG (branching + dedup + debugger).

[View on GitHub](https://github.com/strongdm/cxdb)

> "
>
> CXDB is a self-hosted context store for AI agents. It persists every turn of every conversation with full type awareness, branching support, and a visual debugger.

Observability for AI agents exists. LLM proxies exist. But what's missing is a self-hosted, inexpensive option that is 100% context- and turn-focused. CXDB fills that gap.

## The Gap

LangSmith, Langfuse, Helicone

SaaS-only. Your conversation data lives on someone else's infrastructure.

OpenTelemetry-based tools

Built for distributed tracing. Spans model request trees, not conversations.

LLM proxies (LiteLLM, etc.)

Capture requests, not context. No turn structure, no branching, no type system.

Roll your own (Postgres, S3)

Months of work. No deduplication, no projections, no UI.

## Built for LLM Conversations

Most observability tools assume requests are independent and state is transient. LLM agent conversations are different: append-mostly, branching, typed, and long-lived.

### Turn DAG

Every turn links to its parent. Branch from any point without copying history. Forking is O(1).

### Blob CAS

Payloads are content-addressed (BLAKE3). Repeated payloads stored once. 70%+ storage reduction.

### Append Performance

p50 < 1ms for 10KB payloads. Your agent doesn't slow down to record itself.

### Self-Hosted

Single binary + data directory. No Postgres, no Redis, no Kafka. Your infrastructure.

## Turn DAG, Not Logs

Turn 1 (user request)

↓

Turn 2 (assistant plan)

↓

Turn 3 (tool call)

↓

Turn 4a (approach A fails)

↓

Turn 5a

←→

Turn 4b (fork: try B)

↓

Turn 5b (succeeds)

Both branches share turns 1-3. Forking is O(1): a new head pointer.

## Dynamic Type System

Every payload declares its type and version. The type registry defines how to project msgpack bytes into structured JSON, and how to render it in the UI.

{

"bundle\_id": "mycompany.agents.v1",

"types": {

"mycompany:DeployEvent": {

"versions": { "1": { "fields": { ... } } }

}

}

}

✓

Automatic JSON projection with proper field names

✓

Forward-compatible evolution (add fields, never break readers)

✓

Type-aware rendering in the UI (not just raw JSON dumps)

✓

Custom renderers per type

## Performance

Append latency

p50 < 1ms

p99 < 10ms for 10KB

Concurrent writers

Thousands

Per-context locking

Storage efficiency

70%+

Zstd + dedup

Retrieval

Sub-ms

Over TB-scale datasets

## Architecture

Your AI Agents

Any framework, any language

Binary protocol or HTTP/JSON

↓

CXDB Server

Turn Store

(DAG)

Blob CAS

(dedup)

Type Registry

(schema)

↓

Local Storage

turns.log, blobs.pack, registry/

Binary Protocol

Port 9009. Length-prefixed msgpack frames for high-throughput writers.

HTTP/JSON

Port 9010. REST API for browsers, dashboards, ad-hoc queries.

## Open Source

Apache 2.0, full source. Use it for production observability, internal tools, commercial products, or learning how context stores work.

[strongdm/cxdb

Star, fork, or contribute on GitHub

→](https://github.com/strongdm/cxdb)

Rust server

— Binary protocol + HTTP gateway

Go client library

— High-performance client

React frontend

— Turn visualization and debugging

Type registry

— Projection engine

Kubernetes manifests

— Production deployment

### Summary

Turn-native

Built for LLM trajectories

Type-aware

Dynamic schema system

Efficient

Sub-ms over terabytes

Self-hosted

Your data, no SaaS

Simple

Single binary, no deps

Open source

Apache 2.0

[← All Products](/products)[Build a Factory](/build)[StrongDM ID →](/products/strongdm-id)

---

## 7. StrongDM ID | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/products/strongdm-id

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

StrongDM ID

# StrongDM ID

Identity for humans, workloads, and AI agents with federated authentication and scoped sharing.

[Visit StrongDM ID→](https://id.strongdm.ai/)

> "
>
> Traditional identity infrastructure assumes a person in a browser. In our systems we also have workloads and agents that need to authenticate, prove identity, and receive scoped authorization.

We found that we needed our agents to use the best available authentication primitive to speak to services and other agents. Often this was a SPIFFE SVID attested by a cloud attestor, but not always. We needed one API that yields a credential + proof + scope across {OIDC, SPIFFE, ...}, and could mix and match multiple token types for different levels of sensitivity. And for all of this, we needed to do so in a way that would be fluent and intuitive to a coding agent.

StrongDM ID treats humans, workloads, and AI agents as first-class principals. They share one trust model, one token format, and one authorization framework.

## What Makes It Agentic?

Programmatic Onboarding

Agents can register with a realm and acquire credentials without human intervention

Evidence-Based Identity

Platform attestation (Kubernetes, AWS, Azure, macOS) can replace shared secrets for identity proof

Federated by Default

Use any identity provider the principal already has: Google, Microsoft, Apple, or custom

Bootstrap Defaults

Self-bootstrapping trust domains and certificate authorities with defaults we can audit and change

## Core Capabilities

[### Multi-IDP Federation

Users authenticate via Google, Microsoft, Apple, or any OIDC-compliant provider. StrongDM ID handles federation transparently.](#)[### Workload Identity

SPIFFE-compatible identity for services and containers. Platform attestation replaces passwords and API keys.](#)[### Fine-Grained Authorization

Policy-as-code authorization using Cedar. Attribute-based access control with real-time evaluation.](#)[### Identity-Scoped Sharing

Share content with specific email addresses. Recipients authenticate via their own identity provider and receive scoped access.](#)

[← All Products](/products)[Build a Factory](/build)[Home →](/)

---

## 8. Sharing | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/products/strongdm-id/sharing

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

StrongDM ID

# Identity-Scoped Sharing

Share specific work with email-verified identity and path-scoped access.

## The Problem

You want to share work with someone outside your organization. Common options trade convenience for control:

Public Link

Anyone with the URL can access it. Forward it accidentally? Too bad.

Create an Account

Friction. Another password. Another identity to manage.

Email Attachment

Version control nightmare. Data leaves your system entirely.

## The Solution: ShareGrants

> "
>
> ShareGrants let you grant access to a path for a specific email address.

You specify an email address and a path. The recipient clicks the link, authenticates with their existing identity provider (Google, Microsoft, Apple, etc.), and receives a token scoped to exactly that path.

The recipient signs in with what they already have. Access can expire automatically.

#### Forward Protection

Access requires authenticating as the intended recipient. The email must match the grant.

## The Recursive Demo

### The Recursive Demo

When you share this page with someone external, they'll authenticate via StrongDM ID using their own identity provider (Google, Microsoft, Apple). Their access will be scoped to exactly this path. They'll read about identity-scoped sharing while experiencing it.

## How It Works

1

Create a ShareGrant

Specify the path, recipient email, and expiration. The grant is stored in StrongDM ID.

2

Send the Link

The recipient gets a link to your content. The link itself grants no access.

3

Recipient Authenticates

They sign in with their own identity provider. StrongDM ID verifies their email matches the grant.

4

Scoped Access Granted

They receive a token that allows access only to the specified path. Nothing else.

## Send a Share

Create a share to this page and send it to a colleague or friend. They'll authenticate and see how identity-scoped sharing works.

### Create a Share

Recipient Email

Duration24 hours48 hours7 days

Sharing: `/products/strongdm-id/sharing`

Create Share Link

**CLI alternative:**

```
make share PATH=/products/strongdm-id/sharing TO=email@example.com
```

[← StrongDM ID Overview](/products/strongdm-id)[Build a Factory](/build)[All Products →](/products)

---

## 9. Techniques | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/techniques

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Practical

# Techniques

Patterns we return to frequently while building with the Software Factory

[### Digital Twin Universe (DTU)

Clone the externally observable behaviors of critical third-party dependencies. Validate at volumes and rates far exceeding production limits, with deterministic, replayable test conditions.](/techniques/dtu)[### Gene Transfusion

Move working patterns between codebases by pointing agents at concrete exemplars. A solution paired with a good reference can be reproduced in new contexts.](/techniques/gene-transfusion)[### The Filesystem

Models can navigate repositories quickly and adjust their own context by reading and writing files. Directories, indexes, and on-disk state become a practical memory substrate.](/techniques/filesystem)[### Shift Work

Separate interactive work from fully specified work. When intent is complete (specs, tests, existing apps), an agent can run end-to-end without back-and-forth.](/techniques/shift-work)[### Semport

Semantically-aware automated ports, one time or ongoing. Move code between languages or frameworks while preserving intent.](/techniques/semport)[### Pyramid Summaries

Reversible summarization at multiple zoom levels. Compress context without losing the ability to expand back to full detail.](/techniques/pyramid-summaries)

## The Validation Constraint

Given zero hand-written code and zero traditional review, we required a system that could:

* Grow from cascades of natural-language specifications
* Be validated automatically without semantic inspection of source

Code was treated analogously to an ML model snapshot: opaque weights whose correctness is inferred exclusively from externally observable behavior. Internal structure is treated as opaque.

[← Principles](/principles)[Build a Factory](/build)[Products →](/products)

---

## 10. Digital Twin Users | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/techniques/dtu

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Technique

# Digital Twin Universe

Behavioral clones of the third-party services our software depends on.

We built twins of Okta, Jira, Slack, Google Docs, Google Drive, and Google Sheets, replicating their APIs, edge cases, and observable behaviors.

With the DTU, we can validate at volumes and rates far exceeding production limits. We can test failure modes that would be dangerous or impossible against live services. We can run thousands of scenarios per hour without hitting rate limits, triggering abuse detection, or accumulating API costs.

![Okta twin](/images/1-okta.png)![Jira twin](/images/2-jira.png)![Google Docs twin](/images/3-docs.png)![Slack twin](/images/4-slack.png)![Google Drive twin](/images/5-drive.png)![Google Sheets twin](/images/6-sheets.png)

Behavioral clones of Okta, Jira, Google Docs, Slack, Drive, and Sheets  
(click to enlarge)

## Why DTU?

Creating a high fidelity clone of a significant SaaS application was always possible, but never economically feasible. Generations of engineers may have *wanted* a full in-memory replica of their CRM to test against, but self-censored the proposal to build it. They didn't even bring it to their manager, because they knew the answer would be no.

The DTU is our proof that what was unthinkable six months ago is now routine.

1

High-Volume Validation

Thousands of scenarios per hour without rate limits or API costs

2

Dangerous Failure Modes

Test edge cases that would be impossible against live services

3

No Abuse Detection

Avoid triggering security controls while stress-testing integrations

4

Determinism

Replayable, controlled test conditions for every scenario

## How It Works

🔴

Real Dependency

Google Drive API

→

🔄

Behavioral Clone

DTU Twin

→

✅

Validation at Scale

Unlimited scenarios

The key insight is to replicate behavior at the boundary. We build test doubles from API contracts and observed edge cases, then validate them against the live dependency until we stop finding behavioral differences.

[← All Techniques](/techniques)[Build a Factory](/build)[Gene Transfusion →](/techniques/gene-transfusion)

---

## 11. The Filesystem | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/techniques/filesystem

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Technique

# The Filesystem

Mutable, inspectable world-state. Agents navigate and contour their own context.

Early on, we observed: agents reliably build an on-disk index, write scratch state, and rehydrate context via `rg`/open.

#### The Thought Experiment

If all you had were `$HOME` and `vi`, how would you keep track of an email you just sent, a grocery list, a Slack conversation, or compatibility constraints such as tire sizes versus rims?

## The Answer

The answer is straightforward:

📁

Create directories with meaningful names

📋

Create indexes (typically Markdown)

💾

Write state to disk

In practice this state is most often **Markdown**, but frequently **JSON** or **YAML**, and in specific circumstances **XML**.

## Genrefying

As the hierarchy of concepts evolves, it inevitably becomes unbalanced, redundant, or confusing. At that point, the corrective action is the same as for a human operator: **reorganize**.

> "
>
> In library science this process is called *genrefying*: restructuring information to optimize future retrieval.

Functionally, this resembles a familiar data-structures operation: **rebalancing and reindexing**. Here it is mediated by LLMs operating directly over the filesystem.

## Implications

Self-Organizing Context

Agents can create and maintain their own knowledge structures as they work

Persistent Memory

State survives across sessions. This makes long-running work practical across many model calls.

Inspectable State

Humans can audit, modify, or reset agent state at any time

Composable Knowledge

Multiple agents can share and build on the same filesystem state

The filesystem becomes a substrate for agent memory, state, and coordination. It is both an artifact store and a **mutable, inspectable world-state**.

[← Gene Transfusion](/techniques/gene-transfusion)[Build a Factory](/build)[Shift Work →](/techniques/shift-work)

---

## 12. Gene Transfusion | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/techniques/gene-transfusion

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Technique

# Gene Transfusion

Move working patterns between codebases by pointing agents at concrete exemplars.

Gene transfusion is how we move a working pattern from one codebase into another.

In its basic form, it consists of directing coding agents to concrete exemplars drawn from inside or outside the StrongDM code estate.

#### Example

Identifying Caddy's Let's Encrypt integration as a reference and using it as the basis for synthesizing native Let's Encrypt support in another module.

## Pattern Propagation

Once introduced, patterns spread through a code estate. When we pair a solution with a validation-friendly exemplar, we can reproduce it in other contexts. We use this to:

Cross-Language Application

Reuse patterns across languages (for example, Go to Python or TypeScript)

Direct Inlining

Be inlined directly into an existing system without abstraction overhead

Library Embodiment

Be embodied as a conventional library or dependency relationship

> "
>
> Gene transfusion functions as a mechanism for structure reuse without shared authorship or manual refactoring.

## The Flow

01

Identify Exemplar

Find working implementation (internal or external)

02

Extract Pattern

Agent analyzes structure, invariants, edge cases

03

Synthesize

Generate equivalent implementation in target context

04

Validate

Behavioral tests confirm equivalence

05

Propagate

Pattern becomes available for future transfusions

The key insight is that patterns encode solutions to recurring problems. With a working exemplar and good tests, an agent can reproduce the same behavior in a new context while adapting to local constraints.

[← DTU](/techniques/dtu)[Build a Factory](/build)[Filesystem →](/techniques/filesystem)

---

## 13. Pyramid Summaries | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/techniques/pyramid-summaries

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Technique

# Pyramid Summaries

Reversible summarization at multiple zoom levels. Compress context without losing the ability to expand back to full detail.

Originally inspired by multi-resolution image formats (such as Pyramid TIFF) and the map tiles common to applications like Google Maps, our Pyramid Summaries allow any agent to zoom in or out on any semantic piece.

## Collapsible Detail

Concretely: "Summarize this bug report in 2 words. Now 4. Now 8. Now 16." And so on. Each level preserves the essential meaning while expanding or contracting detail as needed.

Collapsible summaries allow for **rapid enumeration** with less context displacement. An agent can survey hundreds of items at their 2-word level, identify the interesting ones, and expand only those.

## Try It

Click to expand, right-click to compress. Each level doubles the detail:

Bug Report

Login fails silently on Safari.+

~8w

Feature Request

Users want bulk export.+

~8w

Incident Report

Database failover caused 4-minute outage.+

~8w

## Combining with MapReduce

A very common pattern we've found is to combine Pyramid Summaries with MapReduce and Clustering, using appropriate models at each stage. The net effect: a capable model with limited context can "see" much more of the terrain of a problem, then zoom in as required through tool calling.

### Map

Generate pyramid summaries for each item in parallel

### Cluster

Group related items by their compressed representations

### Reduce

Synthesize insights across clusters, expanding detail where needed

## The Executive Parallel

The pattern mirrors how an executive drills down during a diagnostic: starting with a high-level view of the organization, then a department, then a team, and ultimately an individual, expanding detail only where the signal demands it.

> "
>
> Context windows are finite. Attention is precious. Pyramid Summaries let you see the forest and the trees, just not all at once.

[← All Techniques](/techniques)[Build a Factory](/build)[Products →](/products)

---

## 14. Semport | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/techniques/semport

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Technique

# Semport

Semantically-aware automated ports, one-time or ongoing. Move code between languages or frameworks while preserving intent.

Semantic Ports (Semports) are an umbrella term we use for one-time or ongoing automated ports, often between languages.

## Learning from the Best

We have great examples of LLM-native designs in the wild: the [Vercel AI SDK](https://sdk.vercel.ai), the [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/), and others. These examples have already thought through the best loop shapes, the best tool-calling abstractions, and so on. We want to benefit from that work, automatically.

## Dependency Through Translation

Semports deliver changes from an upstream we trust into an internal library we can use. It's a form of dependency, like a traditional library, but the dependency can also be rewritten and adapted to our specific needs, automatically, while our human team members sleep.

In Practice

Once a day we launch an automated check of [openai/openai-agents-python](https://github.com/openai/openai-agents-python). We find this description of agentic primitives best reflects the intended use of the OpenAI APIs. We want to include those intents and patterns in our product, however we need them in Go.

Every time our Semport process wakes, it considers the most recent commits and evaluates whether they apply to the Go implementation. It turns out there are some Python bugs that aren't expressible in Go, or were caught by the coding agent during the original port. [Attractor](/products/attractor) ledgers the fix, runs the tests, tags the release.

One of the most profound aspects of Semport is how little we think about it: the OpenAI team does great work (in Python), and we receive it (in Go) and it just ... works.

If you've read this far, we're curious: should we publish **openai-agents-go** and **openai-agents-rust**? E-mail [justin@strongdm.com](mailto:justin@strongdm.com) or DM [@BuiltByJustin](https://x.com/BuiltByJustin).

## One-Time vs. Ongoing

### One-Time Ports

Migrate a library from one language to another, then own the result

### Ongoing Ports

Continuously sync changes from upstream, merging new features automatically

### Adaptive Ports

Reshape APIs to match internal conventions while preserving semantics

## Why Not Just Use the Original?

Sometimes the original library is in the wrong language. Sometimes it has dependencies we can't accept. Sometimes we need to integrate deeply with internal systems. Semports let us benefit from upstream thinking without being constrained by upstream choices.

[← All Techniques](/techniques)[Build a Factory](/build)[Pyramid Summaries →](/techniques/pyramid-summaries)

---

## 15. Shift Work | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/techniques/shift-work

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Technique

# Shift Work

Distinguishing between interactive and non-interactive system growth.

## Two Modes of Growth

We distinguish between **interactive** and **non-interactive** system growth.

### Interactive

The familiar cadence: generate, clarify, generate, approve, correct.

• Cursor, Claude Code, Codex

• Jointly evolving shared vision

• Expressing human intent into new systems

### Non-Interactive

Tasks that are already fully specified.

• Formal specifications (RFCs)

• Existing working applications

• Execution runs end-to-end once intent is complete

## Functional vs Non-Functional

Historically, software engineering distinguished between *functional* and *non-functional* specification.

#### The Instagram Example

A plausible Instagram clone can be described in a few sentences of functional intent. The technical difficulty of a global, image-oriented social network lies primarily *outside* the functional specification: scalability, performance, availability, security, efficiency, and related properties.

## Non-Interactive Inputs

Canonical examples of non-interactive inputs include:

Formal Specifications

RFC 9113 for HTTP/2, often accompanied by validation suites (h2spec, nghttp2)

Spec + Test Suite = Complete Intent

Existing Working Applications

A system in an older Java dialect serves as a complete behavioral specification for reimplementation in Python

Executable Specification

> "
>
> An existing application constitutes an executable specification.

These cases motivated the development of reliable **non-interactive coding agents**, capable of operating over fully specified intent without human-in-the-loop clarification.

Our Implementation

### Attractor

Our non-interactive coding agent, designed to operate without human interaction over fully specified work.

[Attractor details →](/products/attractor)

[← Filesystem](/techniques/filesystem)[Build a Factory](/build)[Products →](/products)

---

## 16. Weather Report | StrongDM Software Factory

**Source:** https://factory.strongdm.ai/weather-report

[STRONGDM AI](/)

[Story](/)[Principles](/principles)[Techniques](/techniques)[Products](/products)[Weather Report](/weather-report)

Weather Report

# Weather Report

What models we're running today, how they're configured, and what role each one plays in the factory.

[Subscribe via RSS](/weather-report/feed.xml)

**Why do we publish The Weather Report?** The Weather Report started out as a casual internal summary of how each provider and model was performing on our most important use cases. We update it frequently and have found it essential to our process.

As of February 13th, 2026

Happy with gpt-5.3-codex-spark. gpt-5.3-codex continues to be our preferred default implementation model with critiques and suggestions from Opus. Modified: Sprint Planning. Added: UX Ideation, Agentic dialogues, Voice (interactive).

| Use | Models (by preference) | Parameters | Notes |
| --- | --- | --- | --- |
| CS/Math Hard Problems Feb 6 | gpt-5.3-codex | default |  |
| Image comprehension Feb 6 | gemini-3-flash-preview | default |  |
| Frontend Aesthetics Feb 6 | opus-4.6 | default |  |
| Frontend Architecture Feb 6 | gpt-5.3-codex | default |  |
| Architectural Critique Feb 6 | gpt-5.2 | extra high |  |
| Sprint Planning Feb 13 | consensus(opus-4.6, gpt-5.2) | high / extra high |  |
| Devops Tasks Feb 6 | opus-4.6 | default |  |
| QA Orchestration Feb 6 | opus-4.6 | default |  |
| Security review Feb 6 | gpt-5.3-codex | high |  |
| Bulk classification Feb 6 | Any | default | Go up cost and strength as needed |
| Bulk MapReduce Feb 6 | Any | default | Go up cost and strength as needed |
| UX Ideation Feb 13 | gemini-3-pro-image-preview | default | Nano Banana Pro |
| Agentic dialogues Feb 13 | gemini-3-flash-preview | default | General message handling loops with user interaction and limited tool calling |
| Voice (interactive) Feb 13 | gpt-realtime-mini | default |  |

*Consensus* operator refers to an LLM merge of the points from independent plans.

## Log

February 13th, 2026

Happy with gpt-5.3-codex-spark. gpt-5.3-codex continues to be our preferred default implementation model with critiques and suggestions from Opus. Modified: Sprint Planning. Added: UX Ideation, Agentic dialogues, Voice (interactive).

February 6th, 2026

New models this week. We're very happy with gpt-5.3-codex. No problems with Opus 4.6 so far.

---

## Error Log

- `https://factory.strongdm.ai/weather-report/feed.xml`: Skipped non-HTML content-type: application/xml
