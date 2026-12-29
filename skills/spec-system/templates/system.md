# How to write a system design

The file is `docs/system/<name>.md`. It has the decisions that several specs share. A reader needs ten minutes: 200 lines or fewer.

- Write the present decision only. The rejected options go into a decision record.
- Write no code. Two exceptions: a contract between two parts, and the riskiest mechanism.
- Write short sentences: 20 words or fewer, one idea in each. Use a table for facts and a diagram for a structure.
- Mark an assumption with `(assumption)`, and a fact that you could not check with `(not checked)`.

| Part | Content |
|---|---|
| Load and Limits | First, one row for what each kind of user can do in the first version, and one for what stays out. Then one row for each number of step 1: the value and its source. The requests each second at the peak have one row for each kind, and a total. A calculation shows its inputs with their units. For a system that runs today, also the measured value, or `not measured` |
| Overview | A diagram of the parts, also the part that starts each timed job. A table with what each part does, and the data that it owns. Each kind of data has one owner |
| Technologies | One row for each part: the technology, and the number, the limit or the fact of the team that decided it |
| Flows | One part for each main flow: a sequence diagram, then a table with what occurs when each part fails, and when a time limit ends. Together, the flows show each function of the first version. `### Contracts` has the requests and the messages between the parts: name, sender, receiver, data, and what a second delivery does |
| Riskiest Mechanism | The one mechanism that breaks the system if it is wrong. How it works, in code or pseudocode. The test that proves it, and the spec that has this test |
| Resources and Cost | One row for each resource: size, calculation from the numbers of Load and Limits, cost of each month for the expected load and at the peak, link to the official price. The date of the prices, the total and the limit |
| Setup | What a person does one time, in order: accounts, domains, secrets. Name the owner of each secret, never its value |
| Deployment | The environments, how a change goes to production, how to go back, what the team monitors. Mark each step that costs money or changes production: the user starts it |
| Path from Today | Only for a system that runs today. The steps from the old parts to the new ones. After each step, the system works, and there is a way back |
| Specs | The list, in order. Each spec gives something that works. The first one has the setup, the CI/CD, the deployment files and one thin main flow through all parts. Test the riskiest mechanism as early as possible |

````markdown
# System Design: <Name>

**Status:** <Draft or Approved> · **Date:** <YYYY-MM-DD>

<What the system does and for whom, in 2 sentences.>

## Load and Limits

| Fact | Value | Source |
|---|---|---|
| First version | <what each kind of user can do> | <the user> |
| Not in the first version | <what stays out> | <the user> |
| <Kind of request> at the peak | <number> each second | <the user, a measurement, or the calculation> |
| All requests at the peak | <total> each second | <the sum> |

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
