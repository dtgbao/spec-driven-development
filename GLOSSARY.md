# Spec-Driven Development

A plugin that turns a request into agreed requirements, a design that follows them, and tasks that implement it. Then it proves the result. It works for any project, feature or bugfix, in any language.

## Language

### Control

**Agreement**:
The yes of the user to the short statement of what the change must do, before any document exists.
_Avoid_: Gate, sign-off

**Gate**:
A point where the user decides on a finished document or on the finished change. Only the user opens it.
_Avoid_: Check, validation, hard gate

**Check**:
A test of a fact by a script. It can stop the agent, but only for a wrong form, a broken link between documents, or a failed proof.
_Avoid_: Gate, rule

**Guidance**:
Advice that the agent applies with judgment. It never stops the work and needs no recorded reason.
_Avoid_: Rule, warning

### Scope

**Flow**:
One run from a trigger to its saved result or its answer. The trigger is a person, another system or a clock.
_Avoid_: Process, journey

**Main Flow**:
A **Flow** that a person must be able to complete. The **Success Criteria** name it.
_Avoid_: Happy path, user flow

**Success Criteria**:
The **Main Flows** that must work, the inputs that people really use, and the result to measure, for the whole change. They decide if a finding of the review stops the change.
_Avoid_: Ready when, definition of done

**Acceptance Criteria**:
The numbered statements that prove one requirement. The design, the tasks and the review cite them by number.
_Avoid_: Success criteria, rules

**Out of Scope**:
What the user decided not to build in this change. A finding about it is later work.
_Avoid_: Non-goals, future work

### Choices

**Approach**:
The way to build one change, for example a job queue.
_Avoid_: Solution, design approach

**Design Approach**:
The structure of the code: where the rules live, and what each folder holds and imports. Each app of the repository has one, and each change follows it.
_Avoid_: Architecture, approach

**System Design**:
How the parts of a whole system work together, where they run and what they cost. It also gives the order in which several changes build them. It has no code detail, except the contracts between the parts and the riskiest mechanism.
_Avoid_: High-level design, architecture

### Work

**Task**:
One small part of the change with its own **Proof**, its own files and the **Acceptance Criteria** that it satisfies.
_Avoid_: Step, ticket

**Wave**:
A group of **Tasks** that can run at the same time, because no two of them change the same file.
_Avoid_: Phase, batch

**Proof**:
A result that anybody can repeat: a command that ran with its exit code, or an **App Verification** that passed. For a new behavior, the test fails before the code and passes after it.
_Avoid_: Claim, opinion

**App Verification**:
The run of the **Main Flows** in the running app, with evidence. It is required if the repository has a skill that drives the app.
_Avoid_: End-to-end test, manual test, review

**Blocker**:
A finding of the review that must be fixed before the change is ready. It breaks the **Success Criteria**, loses data, opens a **Weakness** or breaks the build.
_Avoid_: Critical bug, P0

**Later Finding**:
A finding of the review that is not a **Blocker**. It is work for another change.
_Avoid_: Technical debt, note

### Security

**Weakness**:
A flaw in the code, the pipeline or the infrastructure that lets a person do or read what the spec does not permit.
_Avoid_: Vulnerability, hole

**Safeguard**:
What prevents a **Weakness**, or limits its damage.
_Avoid_: Control, mitigation

**Scan**:
A run of a tool that looks for a **Weakness** in code, dependencies, images or infrastructure files.
_Avoid_: Security gate, check

**Security Scan**:
A search for each **Weakness** in the code of a repository or of one feature, against the security checklists. Only an explicit request of the user starts it. It proves each **Weakness** and proposes a fix, but it changes no code.
_Avoid_: Scan, security review, audit

### Pipeline

**Merge Check**:
A command that the pipeline runs on a change, and that stops the merge if it fails. A **Scan** can be a **Merge Check**, or only a report.
_Avoid_: Quality gate, gate, CI check

### Operation

**Log Event**:
A named record of what occurred in a **Flow**, with fields that a person or an agent can search.
_Avoid_: Log message, print

**Correlation ID**:
The one ID that all **Log Events** of a run share, also in another process.
_Avoid_: Request ID, trace ID

### Helper skills

**Companion Skill**:
A skill that makes something that stays in the repository of the user: the coding standards, the skill that drives the app, a **System Design** or a decision record. `spec` asks the user before it uses one.
_Avoid_: Helper, dependency

**Offer**:
One question about a **Companion Skill** or a missing tool. A no holds for the repository, so no later spec asks again.
_Avoid_: Suggestion, prompt

**Advisor Skill**:
A skill that helps with one choice: a library, a design approach, a pattern, a database rule, how to protect the code, or how to build and protect its pipeline. It gives examples of a method and never limits what is permitted.
_Avoid_: Catalog, router
