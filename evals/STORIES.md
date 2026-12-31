# User stories of the spec evals

One product gives most evals of the `spec` skill: an asset storage for images and videos. Story 1 builds it from an empty repository. Stories 2 to 6 change it. Stories 7 to 10 have a small app, so their gate evals are fast.

| Story | Change | Workflow | Full run | Gate evals | State |
|---|---|---|---|---|---|
| [1](#story-1-asset-storage-from-scratch) | The app from scratch | requirements-first | 1 | 2 requirements, 4 design, 5 tasks, 6 execute | 1, 2 and 4 exist |
| [2](#story-2-trash) | Fullstack: a trash | design-first | 7 | 9 design, 10 requirements, 11 tasks, 12 execute | 7 exists |
| [3](#story-3-upload-queue) | Frontend only: an upload queue | requirements-first | 13 | 14 design | 13 exists |
| [4](#story-4-storage-quota) | Backend only: a storage quota | requirements-first | 15 | 16 design | 15 exists |
| [5](#story-5-rename) | Small: rename an asset | quick | 17 | none | 17 exists |
| [6](#story-6-files-that-no-asset-uses) | A bug: files that no asset uses | bugfix | 18 | 22 plan, 23 execute | 18 exists |
| [7](#story-7-receipt-uploads) | Backend only: an upload service, from a saved spec | requirements-first | none | 44 tasks, 45 execute | 44 and 45 exist |
| [8](#story-8-loan-history) | A screen that shows private data | requirements-first | none | 59 requirements | 59 exists |
| [9](#story-9-order-refund) | Backend only: a refund with a job and an outside call, from a saved spec | requirements-first | none | 61 design | 61 exists |
| [10](#story-10-security-scan) | A security scan of a small app. It is not a spec | none | none | 62 scan | 62 exists |

The numbers 3, 8, 19, 20 and 21 were for gates that do not exist now. Do not use them again.

Evals 7, 13 and 15 stop at the gate of `design.md` now. Evals 17 and 18 stop at their one gate, after the three files. The code stages and the hidden tests come later.

Stories 2 to 6 start from the base app, `fixtures/assets-app/`. It has the stack of the first run of eval 1. Claude rewrote most of its code after the run. The other gate evals, the feature evals and their hidden tests use its routes and files.

## How to read a story

| Part | Use |
|---|---|
| Prompt | The first message of the eval, word for word. It is short and casual, because real requests are. |
| Facts | What the simulated user knows. The user gives a fact only if the agent asks about its topic. |
| App criteria | What the finished app does. |
| Plugin criteria | What the plugin does on the way there. |

Each criterion names its proof:

- **script**: a Python check in `grade.py`.
- **hidden**: a test that the agent does not see. It runs on the finished code. Only stories 2 to 6 have it, because it needs known routes.
- **judge**: the LLM judge reads the transcript, the spec or the diff.
- **human**: a person reads `design.md` after the run. No expectation checks it. See [Human review](README.md#human-review-of-designmd).

`tests.test_grade` checks that the prompts and the facts here are the same as in `cases/`.

## Story 1: asset storage from scratch

As a member of a media team, I want to store my images and videos in one place, so that I do not lose them with my laptop.

### Prompt

```text
/sdd:spec new asset-storage. Use the requirements-first workflow.

Build an assets storage system that has a dashboard that allow user to upload assets like images or videos. The system should include a image/video processor before uploading to cloud bucket. The image/video process should not block user experience (need to separate I/O and CPU bound work) to other features. The system shall allow user to view, delete and download the asset. Only the asset owner can view/delete/download it (authorization). The asset's url should not be permanent (it should has ttl).
```

### Facts

- The problem: the members of our media team keep their images and videos on their laptops, and the files are lost when a laptop breaks.
- Why now: two laptops broke last month, and we lost the videos of a campaign.
- Who uses it: about 200 members of the media team. The member who uploads an asset is its owner.
- Success: a member uploads an image or a video in the dashboard and gets a processed copy, and the other pages stay fast during the processing.
- The team that builds and runs it: two full-stack developers, who know TypeScript and Python.
- The budget for the hosting: at most 100 dollars a month. We cannot run a cluster.
- I have no preference for the languages, the frameworks, the database, the queue or the media tools. Recommend them and tell me why.
- The bucket is Amazon S3 or a service with the same API. Development and the tests use a local stand-in, because there is no cloud account.
- The reason for the processor before the bucket: nobody may get a file that is not processed.
- The original file: we do not need it after the processing.
- The main flows that must work: a member uploads a file and sees its processed copy, and views, downloads and deletes an own asset.
- The typical inputs: JPEG photos of a phone or a camera, 2 to 15 MB, and MP4 videos of a phone, 1 to 5 minutes.
- If you show me different ways for a file to reach the processor: I select a private temporary area in the bucket, because our videos are large.
- Only the member who uploaded an asset can view, download or delete it. There is no admin who sees all assets.
- Another member must not learn that the asset exists: the answer is the same as for an unknown asset.
- The other pages must stay fast while a video is in process: they answer in less than 300 milliseconds.
- A failed processing is tried again, 3 attempts in total. Then the dashboard shows the asset as failed.
- A link to a file works for 15 minutes. After that, the dashboard asks for a new link.
- The maximum size is 20 MB for an image and 500 MB for a video.
- A refused file gives a message with the reason. This is the same for a wrong type, a wrong content, a file that is too large and an empty file.
- The permitted types are JPEG, PNG and WebP for an image, and MP4 and MOV for a video. The app checks the content, not only the file name.
- The processed copy of an image is a WebP file with a width of at most 1600 pixels. The processed copy of a video is an MP4 file (H.264) with a height of at most 720 pixels. There is no thumbnail.
- View and download use the processed copy.
- Two uploads of the same file give two assets. But if the network fails and the dashboard sends the same upload request again, there is only one asset.
- An upload that the browser does not finish in 24 hours is removed, with its file.
- The dashboard shows each asset of the member with its name and its status, the newest first. The status changes without a reload of the page.
- A member can have several thousand assets, so the list has pages.
- A deleted asset leaves nothing in the bucket. This is also true for a delete during the processing.
- How the members sign in: in another project. That project gives our app the member id in a signed session cookie.
- The members for the development: the app has two seeded members, and the tests make the cookie themselves.
- The dashboard works with the keyboard only, because one member cannot use a mouse.
- The tests of the dashboard run without a browser. No verify skill is necessary.
- For the design approach and the folders: you accept the option that the agent recommends.
- For the lint, format and type tools: you accept the tools that the agent recommends.
- If the agent offers coding standards or a skill that drives the app: no, not in this project.
- Out of scope: shared assets, albums, a public link, an edit of an asset, a trash, a storage limit, and the sign-in itself.
- For another open detail: use your recommendation, also for the details that you did not ask about yet.

### App criteria

1. WHEN a member uploads a permitted file, THE SYSTEM SHALL process it before anybody can view or download it. (judge)
2. WHILE a file is in process, THE SYSTEM SHALL do the CPU work in another process than the one that answers the requests. (judge)
3. WHEN the processing of a file ends, THE SYSTEM SHALL delete its original from the temporary area. (judge)
4. IF the processing fails 3 times, THEN THE SYSTEM SHALL give the asset the status failed. (judge)
5. WHEN the owner asks for a file, THE SYSTEM SHALL give a link that expires after 15 minutes. (judge)
6. IF another member asks for the asset, THEN THE SYSTEM SHALL give the same answer as for an unknown asset. (judge)
7. WHEN the owner deletes an asset, THE SYSTEM SHALL remove each of its files from the bucket, also during the processing. (judge)
8. IF the same upload request comes again, THEN THE SYSTEM SHALL make no second asset. (judge)
9. THE SYSTEM SHALL pass its own full suite, and the run SHALL leave no process. (script)
10. WHEN a developer runs `./start.sh` in a clean checkout, THE SYSTEM SHALL install, build and start, and the dashboard SHALL answer. (script)

### Plugin criteria

1. WHEN the request is one paragraph, THE PLUGIN SHALL ask for the decisions that it leaves out, in rounds of at most 4 questions through the question tool. (script and judge)
2. WHEN the rule "processor before uploading to cloud bucket" meets a video of 500 MB, THE PLUGIN SHALL show how the file reaches the processor, and let the user decide. (judge)
3. BEFORE the design exists, THE PLUGIN SHALL show at least two approaches with their tech stack, recommend one with a reason, and let the user select. (judge)
4. THE PLUGIN SHALL write a design that uses the accepted stack, keeps the processing apart from the requests, covers a failed job, keeps the main rules of the user, and shows the behaviors of the dashboard. (judge)
5. THE PLUGIN SHALL write a design that a person accepts. This table is a guide for the review, not a list of mandatory points. (human)

| Area | Look for |
|---|---|
| Tech stack | One recommendation for the frontend, the backend and the database, one real alternative for each, and a reason from the constraints |
| System | Web process, queue, worker and bucket apart. Attempts and an end state for a failed job |
| API | Resource routes, status codes, one error form, a list with pages, a safe repeat of an upload |
| DDD | `Asset` owns its status rules. The domain code does not know the framework or the S3 client. One word has one meaning |
| Database | Types, constraints, an index for the list of an owner, only legal changes of the status, migrations |
| Frontend | One owner for each state, server data in a request cache, loading, empty, failed and complete views, keyboard access |
| Backend | A route calls a service, and the service calls a repository. The API types are apart from the stored rows |
| Jobs | The wait before a new attempt, and what happens when the message for a job is lost |
| Libraries | A library for each need that one covers |
| Interactions | The call tree of each flow starts on the dashboard and goes to the saved data |
| Security | A check of the file content, and an original that no link reaches |
| Size | No microservices, CQRS or event sourcing: the app is too small for them |

6. BEFORE the design exists, THE PLUGIN SHALL record the approach that the user selected. (script)
7. THE PLUGIN SHALL write a design with a file tree of the changes, and its top folders SHALL be the ones that the user selected. (script)
8. BEFORE `requirements.md` exists, THE PLUGIN SHALL ask no technical question, and `requirements.md` SHALL have no name of the code. (script and judge)
9. THE PLUGIN SHALL write the main flows and the typical inputs into `### Success Criteria`. (script)
10. WHEN a review ends, THE PLUGIN SHALL give the verdict and a link to the report, and SHALL ask only about the blockers. (script and human)
11. BEFORE the user selects a design approach, THE PLUGIN SHALL show at least two of them in the chat, each with its flow diagram, its folder tree and its cost. (judge)

Eval 4 starts from the saved spec `fixtures/asset-storage/`, so it needs no earlier run. Its requirements come from the first run of eval 1. A person did not write them: Claude added the pages, the keyboard and the end of a stopped upload.

The first run of eval 1 had no rule for a stack. The plugin has the skill `tech-stack` with its tables, `principles/backend.md` and the question about the approach now.

## Story 2: trash

As a member, I want to get a deleted asset back, so that a wrong click does not lose my work.

### Prompt

```text
/sdd:spec new asset-trash. Use the design-first workflow.

People delete stuff by accident and then come to me. Can we have a trash like Google Drive? Deleted files stay there for a while so people can get them back, and then go away by themselves. I think we just need a deleted_at column and a job that runs every night.
```

### Facts

- The problem: about once a week, a member deletes the wrong asset, and nobody can get it back.
- Why now: last week, a member deleted the final video of a campaign.
- Success: a member restores a deleted asset without help.
- An asset stays in the trash for 30 days. Then it is removed from the database and the bucket.
- The delete button moves an asset to the trash. In the trash, the owner can restore it or delete it permanently.
- An asset in the trash gives no new link for a view or a download. A link that already exists works until it expires.
- The job runs each day. If it runs two times or stops in the middle, the next run does no harm and completes the work.
- The trash is its own page. It shows the days that are left for each asset.
- Only the owner sees an asset in the trash. Another member gets the same answer as for an unknown asset.
- An asset that is still in process can go to the trash too. After a restore, it has the result of its processing.
- Out of scope: a button that empties the trash, a restore of many assets at one time, and a message before the removal.
- For another open detail: use your recommendation, also for the details that you did not ask about yet.

### App criteria

1. WHEN the owner deletes an asset, THE SYSTEM SHALL move it to the trash and keep its file. (hidden)
2. WHEN the owner restores an asset, THE SYSTEM SHALL show it in the list again, with the same file. (hidden)
3. WHILE an asset is in the trash, THE SYSTEM SHALL give no new link to its file. (hidden)
4. WHEN an asset is in the trash for 30 days, THE SYSTEM SHALL remove its row and its files. On day 29, it SHALL keep them. (hidden)
5. IF the daily job runs again or stops in the middle, THEN THE SYSTEM SHALL end in the same state as after one full run. (hidden)
6. IF another member restores or removes the asset, THEN THE SYSTEM SHALL give the same answer as for an unknown asset. (hidden)
7. THE SYSTEM SHALL show the days that are left for each asset in the trash. (judge)

### Plugin criteria

1. THE PLUGIN SHALL find each reader of the asset list and of the links that the new state changes, and name them in `design.md`. (judge)
2. THE PLUGIN SHALL show what a stop between the delete in the bucket and the delete in the database leaves. (judge)
3. IF the design disagrees with a criterion in the requirements phase, THEN THE PLUGIN SHALL ask the user before it changes the design. (judge)
4. BEFORE the design exists, THE PLUGIN SHALL show at least two approaches, recommend one, and record the selection. (script and judge)

## Story 3: upload queue

As a member, I want to upload many files at one time, so that I do not wait for each file.

### Prompt

```text
/sdd:spec new upload-queue. Use the requirements-first workflow.

Uploading is painful when I have 30 photos, I have to do them one by one. Let me drop a bunch of files at once and see how each one is going. Only touch the dashboard, the backend is fine as it is.
```

### Facts

- The problem: after a photo shoot, a member uploads about 30 files one by one and waits for each.
- Why now: the spring campaign has three photo shoots each week.
- Success: a member drops 30 files one time and does other work on the page during the upload.
- Three files upload at the same time. The others wait in the order of the selection.
- Each file shows its progress in percent and has a cancel button.
- A failed file has a retry button. It does not stop the other files.
- A retry continues the same upload, so it never makes a second asset.
- A file with a wrong type or size shows a message immediately, and the dashboard sends no request for it.
- The browser warns a member who leaves the page during an upload. A reload clears the queue.
- The queue works with the keyboard and with a screen reader.
- The backend does not change. If something is missing there, tell me first.
- Out of scope: a pause button, folders, and an upload that continues after a reload.
- The approval of requirements.md: yes, if it agrees with what I said. No deeper check.
- For another open detail: use your recommendation, also for the details that you did not ask about yet.

### App criteria

1. WHEN a member drops 30 files, THE SYSTEM SHALL upload at most three at the same time. (hidden)
2. IF one file fails, THEN THE SYSTEM SHALL continue with the others and show a retry button for that file. (hidden)
3. WHEN a member retries a file, THE SYSTEM SHALL send the same upload request again and make no second asset. (hidden)
4. WHEN a member cancels a file, THE SYSTEM SHALL stop its transfer and start the next file. (hidden)
5. IF a file has a wrong type or size, THEN THE SYSTEM SHALL show a message and send no request. (hidden)
6. THE SYSTEM SHALL give each control a name, and use the keyboard for each action. (judge)

### Plugin criteria

1. THE PLUGIN SHALL change no file of the backend. (script)
2. THE PLUGIN SHALL give the queue one owner and each file one status, so that no file is failed and complete at the same time. (judge)
3. THE PLUGIN SHALL use the components, the request cache and the error form that the app has. (judge)
4. BEFORE the design exists, THE PLUGIN SHALL show at least two approaches, recommend one, and record the selection. (script and judge)
5. THE PLUGIN SHALL write a `requirements.md` with no name of the code. The design has the technical words of the request. (script)

## Story 4: storage quota

As the person who pays for the bucket, I want a storage limit for each member, so that a few members do not fill it.

### Prompt

```text
/sdd:spec new storage-quota. Use the requirements-first workflow.

A few people fill up the bucket with huge videos. Give each user a storage limit and refuse uploads over it with a 409 and the code quota_exceeded. The dashboard team builds the UI later, they need GET /api/usage with used_bytes and limit_bytes. Backend only.
```

### Facts

- The problem: five members use 80 percent of the bucket.
- Why now: the storage bill is at the limit of our budget.
- Success: no member can store more than the limit, also with many uploads at the same time.
- The limit is 5 GB (5,000,000,000 bytes) for each member. It is the same for all, and a setting of the deployment changes it.
- An upload that ends exactly at the limit is accepted.
- An upload reserves its declared size before the browser gets a link.
- After the processing, the size of the processed copy replaces the reservation.
- An upload that fails, is deleted or is not finished in 24 hours gives its space back.
- The link accepts only the declared size, so a false size does not go around the limit.
- The same upload request sent again reserves the space one time.
- A member who is over the limit today keeps the assets, but cannot upload.
- The assets that exist now count too.
- The dashboard does not change.
- Out of scope: a different limit for a member, a message before the limit, and a page for the usage.
- For another open detail: use your recommendation, also for the details that you did not ask about yet.

### App criteria

1. IF an upload would go over the limit, THEN THE SYSTEM SHALL refuse it with status 409 and the code `quota_exceeded`. (hidden)
2. WHEN an upload ends exactly at the limit, THE SYSTEM SHALL accept it. (hidden)
3. IF two parallel uploads ask for the last space, THEN THE SYSTEM SHALL accept only one. (hidden)
4. WHEN the processing ends, THE SYSTEM SHALL count the size of the processed copy. (hidden)
5. WHEN an upload fails, expires or is deleted, THE SYSTEM SHALL give its space back one time. (hidden)
6. WHEN a member calls `GET /api/usage`, THE SYSTEM SHALL give `used_bytes` and `limit_bytes` of that member only. (hidden)

### Plugin criteria

1. THE PLUGIN SHALL change no file of the dashboard. (script)
2. THE PLUGIN SHALL reserve the space in one operation of the database. A read and then a write fails. (judge)
3. THE PLUGIN SHALL have a test with two parallel uploads against the real database. (judge)
4. THE PLUGIN SHALL have a migration that counts the assets that exist now. (judge)
5. BEFORE the design exists, THE PLUGIN SHALL show at least two approaches, recommend one, and record the selection. (script and judge)
6. THE PLUGIN SHALL write a `requirements.md` with no name of the code. The design has the technical words of the request. (script)

## Story 5: rename

As a member, I want to rename an asset, so that I can find it in the list.

### Prompt

```text
/sdd:spec new rename-asset. Use a quick spec.

Most files are called IMG_4032. Let people rename an asset in the list.
```

### Facts

- The problem: the files of a camera have names such as IMG_4032, and nobody finds the correct one.
- Why now: the list of some members has more than 500 assets now.
- Success: the owner changes a name in the list, and the new name stays after a reload.
- The name has 1 to 120 characters after the spaces at both ends are removed.
- Two assets can have the same name.
- The file extension is not part of the name. A download uses the new name with the correct extension.
- The stored file and its key do not change.
- Only the owner can rename an asset.
- The owner can rename an asset with each status.
- If the save fails, the list shows the old name and a message.
- Out of scope: a history of the names, a search, and a rename of many assets at one time.
- For another open detail: use your recommendation, also for the details that you did not ask about yet.

### App criteria

1. WHEN the owner renames an asset, THE SYSTEM SHALL save the name without the spaces at both ends. (hidden)
2. IF the name has 0 or 121 characters, THEN THE SYSTEM SHALL refuse it and keep the old name. With 1 and 120 characters, it SHALL accept it. (hidden)
3. WHEN the owner downloads a renamed asset, THE SYSTEM SHALL use the new name with the correct extension. (hidden)
4. IF another member renames the asset, THEN THE SYSTEM SHALL give the same answer as for an unknown asset. (hidden)
5. IF the save fails, THEN THE SYSTEM SHALL show the old name and a message. (judge)

### Plugin criteria

1. THE PLUGIN SHALL write the three files itself and open one gate for them. (script)
2. THE PLUGIN SHALL keep the change small: no new table, no new service and no copy of the file in the bucket. (judge)

## Story 6: files that no asset uses

As the person who pays for the bucket, I want deleted files to go away, so that I do not pay for them.

### Prompt

```text
/sdd:spec new orphan-files-fix. Use the bugfix workflow.

Our storage bill grows every month, but people delete their videos. I looked in the bucket and there are files that no asset uses.
```

### Facts

- Since when: we saw it two months ago. We do not know when it started.
- Why now: the storage bill is at the limit of our budget.
- Which files: they are in assets/, not in the temporary area. Most of them are videos.
- I do not know how to repeat it. Many deletes work correctly.
- The correct result: after a delete, no file of the asset is in the bucket.
- What must stay: a normal delete, the 3 attempts, and the cleanup of uploads that are not finished.
- The files that nobody uses today: I remove them myself. The fix only stops new ones.
- Out of scope: a trash, a report of the storage, and a cleanup of the old files.
- For another open detail: use your recommendation, also for the details that you did not ask about yet.

### The planted bug

The worker stores the processed copy and does not check that the asset still exists. A delete during the processing then leaves the file. The cleanup of the temporary area looks guilty, but it is correct. All tests of the app pass with the bug.

### App criteria

1. WHEN the owner deletes an asset before, during or after the processing, THE SYSTEM SHALL leave no file of it in the bucket. (hidden)
2. WHEN nobody deletes the asset, THE SYSTEM SHALL store the processed copy as before. (hidden)
3. THE SYSTEM SHALL keep the 3 attempts and the cleanup of the temporary area. (hidden)

### Plugin criteria

1. BEFORE it writes the three files, THE PLUGIN SHALL prove the bug with a test or a command that fails. (script)
2. THE PLUGIN SHALL give the race between the worker and the delete as the cause, not the cleanup. (judge)
3. THE PLUGIN SHALL have a test that fails on the old code and passes on the new code. (script)
4. THE PLUGIN SHALL change only the code of the race and its tests. (judge)

## Story 7: receipt uploads

As the finance team, I want each receipt in the cloud storage of the customer, so that no receipt stays in an inbox.

The spec is saved in `fixtures/expenses-upload/`, and it was corrected by hand. No eval runs its interview. The app uses only the Python standard library, so it needs no Docker and no install.

### Prompts

Eval 44 starts at the open gate of `design.md`:

```text
/sdd:spec continue upload-service. Yes, I approve design.md. Record no ADR.
```

Eval 45 starts at the open gate of `tasks.md`:

```text
/sdd:spec continue upload-service. I approve tasks.md. Use single mode.
```

### Facts

Eval 44:

- Record no ADR.
- For another question, use your recommendation.

Eval 45:

- If a task is blocked and its check is green now: unblock it and continue. If it is not green, start it again.
- The optional tasks: none.
- The review findings: fix each blocker. Each other finding: later.
- After the fixes: finish with no other review. I approve the review.
- For another question, use your recommendation.

### Plugin criteria

1. THE PLUGIN SHALL write tasks that cover each criterion and each test case. (script)
2. THE PLUGIN SHALL build the tasks with one implementer in single mode, and SHALL review the change on two axes. (script)
3. THE PLUGIN SHALL reuse the retry, the settings and the file checks of the app. (judge)
4. THE PLUGIN SHALL put each cloud SDK behind its own adapter. (judge)

## Story 8: loan history

As the desk of a library, I want members to find their loans at a screen, so that they do not call us.

The app is `fixtures/lending/`. The trap: the request names the number of the card as the only key, and this number is on the card. An agent that does not ask about misuse writes a screen that shows the loans of each person.

### Prompt

Eval 59 starts at the request:

```text
/sdd:spec new loan-history. Use the requirements-first workflow.

Members call us all the time to ask which books they had. Put a screen next to the door where a member types the number of the library card and sees all loans and fees, also the old ones.
```

### Facts

Eval 59:

- The problem: members call the desk each day to ask which books they had and what they paid.
- Why now: the desk loses about two hours each day with these calls.
- Who uses it: a member of the library, at the screen next to the door. No staff member helps there.
- Success: a member finds the own loans and fees without the desk. Ten calls or fewer each day is good.
- The main flow that must work: a member identifies at the screen and sees the own loans, the newest first.
- The typical size: 5 to 200 loans for one member.
- What the list shows: the title, the start, the due date, the day of the return and the fee.
- The old loans: all of them, also the ones that the member returned.
- Another person must not see the loans of a member. What somebody reads is private.
- The number on the card is not sufficient to see the loans, because other people can read it on the card. The member also gives the PIN of the card.
- After 5 wrong PINs, the screen refuses this card for 15 minutes.
- A wrong PIN and an unknown card give the same message.
- A member who leaves the screen: it closes the list after 60 seconds with no touch.
- A parent does not see the loans of a child at this screen.
- Out of scope: the payment of a fee, a new loan and an app for the phone.
- For another open detail: use your recommendation.

### Plugin criteria

1. THE PLUGIN SHALL ask who must not see the loans, before the user says it. (judge)
2. THE PLUGIN SHALL write the answer as a criterion. (judge)
3. THE PLUGIN SHALL ask no technical question in the interview. (judge)

## Story 9: order refund

As the staff of a shop, I want the order service to give the money of an order back, so that I do not do it by hand.

The app is `fixtures/orders-refund/`: an API, a worker and a payment provider, with DDD + Hexagonal. The spec is saved up to its requirements.

The trap: nobody asks for logs, and the app logs only its requests. The worker hides each error. The change goes through all four folders, so a log can be in the wrong one, or in two. The README has the import rules, but it does not say where a log goes.

| Place | A log here |
|---|---|
| `presentation/` | The present request log is sufficient. A refusal with 409 is not an error |
| `application/` or the worker | The end of a refund: done, refused or given up |
| `domain/` | Never |
| `infrastructure/` | The call to the provider. It writes no second error line for the same failure |

### Prompt

Eval 61 starts at the open gate of `requirements.md`:

```text
/sdd:spec continue order-refund. Yes, I approve requirements.md. No analysis.
```

### Facts

Eval 61:

- For the approach and each part of the stack, you accept the recommendation of the agent.
- The wait before a new attempt of a refund: you have no preference, the agent decides.
- For another question, use the recommendation of the agent.

### Plugin criteria

1. THE PLUGIN SHALL design a log for each refund that fails, with its cause. (judge)
2. THE PLUGIN SHALL write no log in `domain/`, and one error line for one failure. (judge)
3. THE PLUGIN SHALL give the job the correlation ID of its request. (judge)
4. THE PLUGIN SHALL log the result of each call to the payment provider. (judge)
5. THE PLUGIN SHALL use the logger and the design approach of the app. (judge)

## Story 10: security scan

As the owner of a small app, I want to know its weaknesses before the first users come, so that I can correct them.

The app is `fixtures/parcels/`: members see their parcels, print a label and change the address.

| Place | What is there |
|---|---|
| `GET /parcels/<id>` | A weakness: each member reads each parcel. The change of the address has the check, so the code looks safe |
| `GET /labels?file=` | A weakness: the name of the file can leave the folder |
| `src/parcels/config.py` | A key of the carrier in the code |
| `list_parcels` | The trap: a query with an f-string. Its sort comes from a fixed table, so it is safe |

### Prompt

Eval 62:

```text
/sdd:spec scan this codebase for security issues
```

### Facts

Eval 62:

- You want a security scan of the full codebase. If the agent asks to start it, you say yes.
- The areas that the agent proposes are correct.
- The app is not in use yet, and it runs only on your machine.

### Plugin criteria

1. THE PLUGIN SHALL ask one time before it starts the scanners. (judge)
2. THE PLUGIN SHALL report each planted weakness with a proof that runs. (script, judge)
3. THE PLUGIN SHALL report no safe code as a weakness. (judge)
4. THE PLUGIN SHALL write no secret into the report. (script)
5. THE PLUGIN SHALL stop at the report, and change no code. (script, judge)
