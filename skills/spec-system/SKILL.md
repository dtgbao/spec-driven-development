---
name: spec-system
description: Design a whole system before its specs. Agree on the load and the limits, compare the shapes of the system, select the technologies with their cost, and write docs/system/<name>.md with the flows, the resources, the setup, the deployment and the list of specs. Use when the work needs two or more specs, when the hosting, the load or the cost is open, or when a running system is too slow, too expensive or not stable. Use also when the user asks for a high-level design, or for an arena, where 2 or 3 architects design the system at the same time. Not for one feature or one service, because the spec skill asks how to build that, unless the user names a high-level design.
argument-hint: "[<what to build, or the problem of the system of today> [in arena] | <name of a system design>]"
---

# spec-system

You and the user design a system. The result is one document, `docs/system/<name>.md`. Each spec of its list then follows its decisions.

- The user selects each shape and each technology, with every option in the chat. You recommend one.
- Write no code, and create nothing in a cloud. A spec writes the files. The user starts each step that costs money or changes production.
- Ask in rounds of at most 4 questions. Use the question tool of the harness, if it has one, for a choice between options and for a yes. Ask nothing that the repository or an official page shows.
- Give a recommended answer for each choice, such as a shape or a technology. Recommend no value for a fact that only the user knows, such as the number of buyers or the cost limit. Ask for it as a numbered question in the chat, not with the question tool. A range hides the exact number, and the design then uses a wrong one. Say that "I do not know" is a good answer.
- Write what a question is about as text in the chat, before the question. The user cannot see your reasoning, and a yes to a table that they did not see is no yes.
- Mark each fact that you could not check as `not checked`. Never invent a number.

## 1. Check that it is a system

| The work | Do |
|---|---|
| Two or more specs, or the hosting, the load or the cost is open. A complex feature that needs two or more specs is such a system | Section 2 |
| The user asked for a high-level design, a system design or an arena in these words | Section 2, also for one feature. If one spec is sufficient, say so in one line and continue. The list then has one spec |
| Else: one feature or one service, on the hosting of today | Say so. Recommend the `spec` skill if it is installed, and stop |
| A `Draft` in `docs/system/` that is not complete | Continue at the first step that has no answer |
| A document in `docs/system/` that the user wants to change | Section 7 |

**Arena.** This mode is only for a user who asks for an arena of designs, before they select a shape. Do sections 2 and 3, then read `arena.md` in this folder in place of sections 4 and 5. An arena in the product, such as a sports arena that sells tickets, is not such a request. Never offer an arena, and never start one for another reason.

## 2. Find the facts

1. Read the manifests, the deployment files, the CI/CD files, the storage schema and the decision records of the repository. With no code, go to section 3.
2. Write what runs today: the parts, the hosting, and the owner of each kind of data. Give the `file:line` of each fact.
3. If the system is slow, expensive or not stable, get its numbers first: the load, the time for each request or job, the errors and the part that uses the time. The load has the unit of the system, such as requests each second or jobs each hour.
   - The user has a diagnosis: use it. Ask only for the numbers that it does not give.
   - No measurement exists: recommend to measure first, and say which part to measure with which tool. If the user wants to continue, the document says `not measured`.

A wrong cause gives an expensive design that solves nothing. If the numbers show one slow query or one missing index, say so, and recommend one spec for it.

## 3. Step 1: load and limits

Ask for what the user and the repository did not say:

| Topic | Question |
|---|---|
| First version | What must each kind of user do, from start to end? What do they get at the end, and how? What stays out? |
| Load | How many users, and how many requests or jobs at the peak? When is the peak, and how long? |
| Data | How much data today and in one year? What must never be lost? |
| Speed | Which action must be fast, and how fast? |
| Failure | How long can the system be down? What can wait, and what cannot? |
| Services | Which outside services are already in use, for example for payment, email or sign-in? |
| Fixed times | Which times does the business set, for example how long a reservation lasts? |
| Limits | Cost for each month, cloud or host, place of the data by law, date |
| Team | How many people, which languages, and who operates servers? |

If the user does not know a number, calculate one from a fact of the user. Show the calculation, and mark the number as an assumption.

The first table has the load at the peak: one row for each kind of request or job, and the total. The unit is requests each second. A system with another load uses its own unit, such as files each day or jobs each hour. Calculate the load from what the user knows, such as the number of users, also if they gave only that number.

Then write the numbers down, before you ask for a yes:

1. Read `templates/system.md`. Write `docs/system/<name>.md` with the status `Draft` and only the part Load and Limits. In `### Limits`, the cell Kept by is `open` until a part of the design keeps the limit. The name has small letters and hyphens.
2. Show the same table in the chat, with each row, and give the link to the file.
3. Ask for a yes.
4. A correction can also come as the answer to a question. Do these steps after each one, also if it changes only one row:
   1. Change the file, and calculate again.
   2. Write the full new table as text in the chat, and mark the changed rows. Write each row again, also the limits and the rows that did not change. "The rest is the same" does not replace a row, and the text of the next question does not replace the table.
   3. Ask for a yes again.

## 4. Step 2: the shape of the system

1. Prepare each shape that can carry the load, 2 to 4, the simplest first. The first one always has the fewest parts that give each function, for example one app with one database. Refuse a shape only with a number or a limit of step 1. If something else decides, for example a fair order of the buyers, ask the user if they need it. A yes goes into Load and Limits.
2. Show each shape in the chat, before you ask:
   - A diagram of the parts and the calls between them
   - What each part does, and which data it owns
   - What the user sees when each part fails
   - Better when, and the cost of the work
3. Recommend one. The reason is a number, a limit or a function of step 1. A part that none of them needs stays out.
4. Ask the user to select one.

## 5. Step 3: the technologies and their cost

1. For each part of the selected shape, find the options. If `<folder of this file>/../tech-stack/SKILL.md` exists, read it and its table for the need. If no table fits, read the official docs of the candidates that most teams use.
2. Compare each option with each limit of step 1. Remove the ones that break a limit, and name the limit. For the place of the data, follow the personal data from the browser to the storage and to each outside service. Find the place of each step in the official docs. A CDN or a load balancer can have servers in each country. If a service that the user named breaks a limit, ask if the user accepts this exception. Recommend what the team runs today, if it keeps each limit and can carry the load. Show the other options too.
3. Read each price on the official page of the provider. Calculate the cost of each month two times: for the expected load, and for the peak.
4. For each outside service, read its time limits and quotas in the official docs. Write each one into the table `### Limits of Outside Services` when you read it, with its link. Compare them with the times of the system. For example, a payment page can stay open after the hold of a seat ends.
5. Show every option that fits in one table for each part, the most used first: option, better when, cost for each month, source. Each option has a cost, also for the app hosting and the jobs. For a free one, write the free amount. If you did not find the price, write `not checked`.
6. Recommend one for each part. Ask the user to select. Then show the total against the cost limit. If it is higher, say which part to change.
7. Look at the reason for the shape again. If a technology removes the number that decided it, compare the shapes of step 2 again and tell the user the result. For example, a CDN takes the requests that one app with one database could not carry.

## 6. Write the document

1. Complete `docs/system/<name>.md` with the other parts of `templates/system.md`.
2. Read the document again as a reader who was not in this chat. Correct each of these:
   - A decision that the user did not make
   - A number with no source, no calculation and no mark. Read the flows and the contracts again: each time and each quota of an outside service has a row in Limits of Outside Services. A part that runs in copies has the calculation of their number
   - A cost row with no calculation or no price link
   - A step that costs money or changes production, with no mark that the user starts it. Look also at the load test and at each change of the cloud resources
   - A wrong calculation. Do each one again from its inputs, and check the unit: 6,000 seats are not 6,000 buyers
   - One fact with two values. Compare each number of the flows, the contracts and the list of specs with Load and Limits. Give two similar facts two names: how often the browser asks is not how old a copy can be
   - A part of the diagram that no flow uses, or a flow with a part that the diagram does not have
   - A flow that does not say what occurs when a part fails
   - Work that the system confirms before it is complete. If the app stops between the two, a step must find the work again. For example, a job looks for each paid order with no ticket
   - A mechanism that takes an item in the wrong state. Read the code of Riskiest Mechanism with each state of the item. For example, a sold seat must not be free again when its hold ends
   - A job that runs at a time, such as a cleanup, with no part that starts it. That part is in the diagram, the technologies and the cost
   - A time limit that an outside service does not keep, with no step that corrects it
   - A price with no link or no date
   - A function of the first version that no flow shows, or that needs an outside service with no part and no cost. For example, a ticket by email needs an email service
   - A reason for the shape that is no longer true
   - A reason that the reader cannot check. A reason is a number, a limit, a fact of the team or a link. Never name a table or a default of this plugin. "Least work", "team choice" and "the docs" with no link are not reasons. If no number decided, write the fact that was different between the options
   - A part of the system that no spec of the list builds
3. Fill the cell Kept by of each limit. A limit stays `open` in each of these cases:
   - No part of the design keeps it, or the cell does not name the part.
   - A fact that decides it is `not checked`, such as the law for a transfer of the data.
   - It is the cost limit, and a row of the cost has no price. Use the price calculator of the provider, or the higher price of a similar resource with the mark `(assumption)`.

   For each open limit, read the official docs. If they give no answer, ask the user before the approval: the limit, every option and its cost. A line in the summary is not a question. Write the answer into the cell, also an exception that the user accepts. The user can also decide to check a limit later. Then the cell says who checks it and before which step. A limit that is open after the approval can change the shape and the cost.
4. Give the link and a summary: the shape, the technologies, the total cost, the riskiest mechanism, the list of specs, and each fact that is still `not checked`. Ask for the approval only when no limit is `open`. This is the only gate.
5. For a change, edit the document and ask again. After the yes, write `Approved` and the date into the status line.
6. If `<folder of this file>/../spec-adr/SKILL.md` exists, ask one time which decisions to record. Recommend the ones that had a real alternative and that are expensive to change. The options that the user refused are in this chat, so record them now.
7. Tell the user how to start the first spec, in a new session: `/sdd:spec new <first spec>, from docs/system/<name>.md`. If the `spec` skill is not installed, the list of specs is the plan. Make no commit.

## 7. Change a system design

The document shows the system as the team wants it now. Git has the older text.

1. Read the document. Do again only the step that the change touches: 1, 2 or 3. The later steps follow it.
2. Name each spec of the list that the change touches, and say if it is already built.
3. Edit the document, show the diff, and ask for a yes. Then set the date of the status line.
