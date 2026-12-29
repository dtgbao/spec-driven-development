# How to write a system design

The file is `docs/system/<name>.md`. It has the decisions that several specs share. A reader needs ten minutes: 200 lines or fewer.

- Write the present decision only. The rejected options go into a decision record.
- Write no code. Two exceptions: a contract between two parts, and the riskiest mechanism.
- Write short sentences: 20 words or fewer, one idea in each. Use a table for facts and a diagram for a structure.
- Mark an assumption with `(assumption)`, and a fact that you could not check with `(not checked)`.

| Part | Content |
|---|---|
| Load and Limits | First, one row for what each kind of user can do in the first version, and one for what stays out. For a system that runs today, the first row says what they can do after the change. Then one row for each number of step 1: the value and its source. The load at the peak has one row for each kind of request or job, and a total. Its unit fits the system, such as requests each second or files each day. A calculation shows its inputs with their units. `### Limits` has one row for each limit of the user, and the part of the design that keeps it. For the place of the data, the cell names each step: the way to the app, the storage, and each outside service. For a system that runs today, also the measured value, or `not measured` |
| Overview | A diagram of the parts, also the part that starts each timed job. A table with what each part does, and the data that it owns. Each kind of data has one owner |
| Technologies | One row for each part: the technology, and the number, the limit or the fact of the team that decided it. A part that runs in copies has their number at the peak: load / load of one copy. `### Limits of Outside Services` has one row for each time or quota of a service that this document uses, with its link |
| Flows | One part for each main flow: a sequence diagram, then a table with what occurs when each part fails, and when a time limit ends. Use commas in the text of a sequence diagram, because a semicolon ends the statement and breaks the diagram. Together, the flows show each function of the first version. `### Contracts` has the requests and the messages between the parts: name, sender, receiver, data, and what a second delivery does |
| Riskiest Mechanism | The one mechanism that breaks the system if it is wrong. How it works, in code or pseudocode. The test that proves it, and the spec that has this test |
| Resources and Cost | One row for each resource, also for the test environment and the load test: size, calculation from the numbers of Load and Limits, cost of each month for the expected load and at the peak, link to the official price. The date of the prices, the total and the limit |
| Setup | What a person does one time, in order: accounts, domains, secrets. Name the owner of each secret, never its value |
| Deployment | The environments, how a change goes to production, how to go back, what the team monitors. For a new system, a merge deploys only code, and the user starts each change of the cloud resources, in each environment. If the team applies them from a merge today, keep that way and mark the merge. Mark each step that costs money or changes production, also the load test: the user starts it |
| Path from Today | Only for a system that runs today. The steps from the old parts to the new ones. After each step, the system works, and there is a way back |
| Specs | The list, in order. Each spec gives something that works. The first one has one thin main flow through all parts. It also has the setup, the CI/CD and the deployment files that do not exist yet. Test the riskiest mechanism as early as possible |

````markdown
# System Design: <Name>

**Status:** <Draft or Approved> · **Date:** <YYYY-MM-DD>

<What the system does and for whom, in 2 sentences.>

## Load and Limits

| Fact | Value | Source |
|---|---|---|
| First version | <what each kind of user can do> | <the user> |
| Not in the first version | <what stays out> | <the user> |
| <Kind of request or job> at the peak | <number> each <second, or the unit of the system> | <the user, a measurement, or the calculation> |
| All requests or jobs at the peak | <total> each <same unit> | <the sum> |

### Limits

| Limit | Value | Source | Kept by |
|---|---|---|---|
| <cost, place of the data, down time, cloud, services of today, fixed times, date, team> | <value> | <the user> | <the part of the design, or `open`> |

## Overview

```mermaid
flowchart LR
  <parts and calls>
```

| Part | Does | Owns |
|---|---|---|
| <part> | <one job> | <kind of data, or —> |

## Technologies

| Part | Technology | Reason |
|---|---|---|
| <part> | <technology> | <the number, the limit or the fact of the team that decided it> |

### Limits of Outside Services

| Service | Limit | What the system does |
|---|---|---|
| <service> | [<time or quota>](<official page>) | <how the design keeps it> |

## Flows

### <Name of the flow>

```mermaid
sequenceDiagram
  <steps between the parts>
```

| Failure | Result |
|---|---|
| <part that fails, and when> | <what the user sees, and what the system does> |

### Contracts

| Contract | From → to | Data | Second delivery |
|---|---|---|---|
| <request or message> | <part> → <part> | <fields> | <result> |

## Riskiest Mechanism

<What must be true, and how it works.>

**Test:** <load or order of events> → <result>. Spec <number> has it.

## Resources and Cost

Prices of <YYYY-MM-DD>, in <currency> for each month.

| Resource | Calculation | Expected | Peak adds | Price |
|---|---|---|---|---|
| <resource and size> | <unit price × use> | <cost> | <cost> | [<provider>](<official page>) |
| **Total** | Limit: <limit> | <cost> | <cost> | |

## Setup

1. <What a person does one time.>

## Deployment

<Environments. How a change goes to production. How to go back. What the team monitors.>

## Path from Today

1. <Step.> Way back: <how>.

## Specs

| # | Spec | Result | Needs |
|---|---|---|---|
| 1 | `<name>` | <what works after it> | — |
````
