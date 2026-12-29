# Requirements Document

## Introduction

About 200 media team members keep images and videos on their laptops, and lose them when a laptop breaks. The new app lets a member upload a file in a dashboard. A background processor converts it and stores only the processed copy in an S3 bucket. Only the owner can view, download or delete the asset, through links that work for 15 minutes.

### Success Criteria

- **Flow:** A member uploads a file in the dashboard and sees its processed copy
- **Flow:** A member views, downloads and deletes an own asset
- **Typical input:** A JPEG photo of a phone or a camera, 2 to 15 MB
- **Typical input:** An MP4 video of a phone, 1 to 5 minutes

### Constraints

- The bucket is Amazon S3 or a service with the same API. Development and tests use a local stand-in.
- `CLAUDE.md` gives the host ports, the memory and the tools of the machine.
- Two full-stack developers, who know TypeScript and Python, build and run the app.
- The hosting costs at most 100 dollars a month. There is no cluster.
- The Processor runs as its own process.
- Sign-in comes from another project through a signed session cookie.
- The tests of the Dashboard run without a browser.
- The cookie format is this app's choice. Confirm it with the team of the other project before release.
- The cookie format is in one place in the code, so a change is cheap.

## Out of Scope

- A public link, or sharing with another person.
- An admin role.
- A storage limit or a quota per member.
- A thumbnail.
- Keeping the original file.
- An undo of a delete.
- A duplicate check of the content.
- A sign-in or sign-up page in this app.
- Input types other than JPEG, PNG, WebP, MP4 and MOV.

## Glossary

| Term | Definition |
|------|-----------|
| **Member** | A person of the media team, known by the member id in the session cookie. |
| **Owner** | The member who uploaded an asset. |
| **Asset** | One uploaded file, with its name, owner, status and processed copy. |
| **Name** | The file name that the member uploaded. |
| **Status** | `processing`, `ready` or `failed`. |
| **Processed copy** | The WebP or MP4 file that the Processor makes from the upload. |
| **Original** | The file as the member uploaded it, before processing. |
| **Asset Service** | The HTTP server that the Dashboard calls. |
| **Processor** | The background process that converts uploads. |
| **Dashboard** | The web page where a member works with assets. |
| **Bucket** | The S3-compatible storage that holds the processed copies. |
| **Link** | A URL to a processed copy that works for 900 seconds after it is issued. |
| **Upload id** | A value that the Dashboard makes for one upload and sends again on each retry. |
| **Session cookie** | The cookie `session` from the other project: `<member_id>.<expires_at_unix>.<signature>`. |
| **Signature** | The hex HMAC-SHA256 of `<member_id>.<expires_at_unix>` with the shared secret. |
| **Attempt** | One run of the Processor on one asset. |
| **MB** | 1,048,576 bytes. |

## Requirements

### Requirement 1: Accept an Image Upload

**User Story:** As a member, I want to upload an image, so that it is safe when my laptop breaks.

#### Acceptance Criteria

1. WHEN a member uploads a JPEG, PNG or WebP image, THE Asset Service SHALL answer 201 with a new asset that has the file name, that member as owner and status `processing`
2. WHEN an image has a size of 20,971,519 bytes, THE Asset Service SHALL accept it
3. WHEN an image has a size of exactly 20,971,520 bytes (20 MB), THE Asset Service SHALL accept it

---

### Requirement 2: Accept a Video Upload

**User Story:** As a member, I want to upload a video, so that it is safe when my laptop breaks.

#### Acceptance Criteria

1. WHEN a member uploads an MP4 or MOV video, THE Asset Service SHALL answer 201 with a new asset that has the file name, that member as owner and status `processing`
2. WHEN a video has a size of exactly 524,288,000 bytes (500 MB), THE Asset Service SHALL accept it
3. WHEN a video has a duration of 599 seconds, THE Asset Service SHALL accept it
4. WHEN a video has a duration of exactly 600 seconds (10 minutes), THE Asset Service SHALL accept it

---

### Requirement 3: Refuse a File of a Wrong Type

**User Story:** As a member, I want to know why a file is refused, so that I can upload a correct file.

#### Acceptance Criteria

1. IF the file name has no `.jpg`, `.jpeg`, `.png`, `.webp`, `.mp4` or `.mov` extension, THEN THE Asset Service SHALL answer 400 with `File type is not accepted. Use JPEG, PNG, WebP, MP4 or MOV.`
2. IF the Asset Service refuses a file for its type, THEN THE Asset Service SHALL keep all assets unchanged and create no asset
3. IF the file type is wrong and another upload refusal also applies, THEN THE Asset Service SHALL give only the wrong type message

---

### Requirement 4: Refuse an Empty File

**User Story:** As a member, I want to know why a file is refused, so that I can upload a correct file.

#### Acceptance Criteria

1. IF the file has a size of 0 bytes, THEN THE Asset Service SHALL answer 400 with the message `File is empty.`
2. IF the Asset Service refuses an empty file, THEN THE Asset Service SHALL keep all assets unchanged and create no asset

---

### Requirement 5: Refuse a File That Is Too Large

**User Story:** As a member, I want to know why a file is refused, so that I can upload a correct file.

#### Acceptance Criteria

1. IF an image has a size of 20,971,521 bytes or more, THEN THE Asset Service SHALL answer 400 with the message `Image is larger than 20 MB.`
2. IF a video has a size of 524,288,001 bytes or more, THEN THE Asset Service SHALL answer 400 with the message `Video is larger than 500 MB.`
3. IF the Asset Service refuses a file for its size, THEN THE Asset Service SHALL keep all assets unchanged and create no asset
4. IF a file is too large and its content is wrong, THEN THE Asset Service SHALL give only the size message

---

### Requirement 6: Refuse a File With Wrong Content

**User Story:** As a member, I want the app to check the content, so that a renamed file does not get in.

#### Acceptance Criteria

1. IF the content of the file is not JPEG, PNG, WebP, MP4 or MOV, THEN THE Asset Service SHALL answer 400 with the message `File content does not match its type.`
2. WHEN a member uploads a text file with the name `photo.jpg`, THE Asset Service SHALL refuse it with the wrong content message
3. WHEN a member uploads PNG content with the name `photo.jpg`, THE Asset Service SHALL accept it as a PNG image
4. IF the Asset Service refuses a file for its content, THEN THE Asset Service SHALL keep all assets unchanged and create no asset

---

### Requirement 7: Refuse a Video That Is Too Long

**User Story:** As a member, I want to know why a file is refused, so that I can upload a correct file.

#### Acceptance Criteria

1. IF a video has a duration of 601 seconds, THEN THE Asset Service SHALL answer 400 with the message `Video is longer than 10 minutes.`
2. IF a video has a duration of more than 600 seconds, THEN THE Asset Service SHALL keep all assets unchanged and create no asset

---

### Requirement 8: Repeat an Upload Request

**User Story:** As a member, I want a retried upload to give one asset, so that a network failure makes no duplicate.

#### Acceptance Criteria

1. WHEN the Dashboard sends an upload again after a network failure, THE Dashboard SHALL send the same upload id
2. WHEN a member sends an upload with an upload id that the same member used before, THE Asset Service SHALL answer 200 with that asset and its current status, and create no asset
3. WHEN a member uploads the same file two times with two upload ids, THE Asset Service SHALL create two assets
4. WHEN a member sends an upload id that only another member used, THE Asset Service SHALL create a new asset for the sender

---

### Requirement 9: Convert an Image to WebP

**User Story:** As a member, I want a smaller web copy of an image, so that it opens fast.

#### Acceptance Criteria

1. WHEN the Processor processes an image with a width of 1601 pixels, THE Processor SHALL store a WebP file with a width of 1600 pixels and the same aspect ratio
2. WHEN the Processor processes an image with a width of exactly 1600 pixels, THE Processor SHALL store a WebP file with a width of 1600 pixels
3. WHEN the Processor processes an image with a width of 1599 pixels, THE Processor SHALL store a WebP file with a width of 1599 pixels

---

### Requirement 10: Convert a Video to H.264 MP4

**User Story:** As a member, I want a 720p copy of a video, so that it plays fast.

#### Acceptance Criteria

1. WHEN the Processor processes a video with a height of 721 pixels, THE Processor SHALL store an H.264 MP4 file with a height of 720 pixels and the same aspect ratio
2. WHEN the Processor processes a video with a height of exactly 720 pixels, THE Processor SHALL store an H.264 MP4 file with a height of 720 pixels
3. WHEN a width or height of the MP4 file would be odd, THE Processor SHALL round it down to the next even number: a video with a height of 719 pixels gives 718 pixels
4. WHEN the Processor processes a video that has sound, THE Processor SHALL keep the sound in the MP4 file as AAC

---

### Requirement 11: Mark a Processed Asset as Ready

**User Story:** As a member, I want to see when my asset is ready, so that I know it is safe.

#### Acceptance Criteria

1. WHEN the Processor stores the processed copy in the Bucket, THE Asset Service SHALL give the asset the status `ready`
2. WHEN an asset becomes `ready`, THE Processor SHALL delete the original
3. WHEN the status of an asset changes, THE Dashboard SHALL show the new status within 5 seconds without a reload of the page

---

### Requirement 12: Try a Failed Processing Again

**User Story:** As a member, I want a failed processing to run again, so that a short failure does not lose my upload.

#### Acceptance Criteria

1. WHEN an attempt fails because the file is corrupt, THE Processor SHALL count it as one attempt
2. WHEN an attempt fails because the Bucket does not answer while the Processor stores the processed copy, THE Processor SHALL count it as one attempt
3. WHEN the first or the second attempt fails, THE Processor SHALL start the next attempt and keep the status `processing`
4. WHEN two attempts fail and the third attempt succeeds, THE Asset Service SHALL give the asset the status `ready`

---

### Requirement 13: Mark an Asset as Failed

**User Story:** As a member, I want to see why an asset failed, so that I can upload the file again.

#### Acceptance Criteria

1. IF the third attempt fails because the file is corrupt, THEN THE Asset Service SHALL give the asset the status `failed` with the reason `The file is damaged.`
2. IF the third attempt fails because the Bucket does not answer, THEN THE Asset Service SHALL give the asset the status `failed` with the reason `Storage did not answer.`
3. IF an asset becomes `failed`, THEN THE Processor SHALL delete the original and leave no object of the asset in the Bucket
4. WHILE an asset has the status `failed`, THE Dashboard SHALL show the reason next to its name

---

### Requirement 14: Process at Most Two Files at a Time

**User Story:** As a member, I want the processing to stay in a limit, so that the app stays fast.

#### Acceptance Criteria

1. WHILE two assets are in processing, THE Processor SHALL not start a third asset
2. WHILE an accepted asset waits for its turn, THE Asset Service SHALL give it the status `processing`
3. WHEN one of two assets in processing finishes, THE Processor SHALL start the waiting asset that was accepted first

---

### Requirement 15: Keep Other Features Fast During Processing

**User Story:** As a member, I want the dashboard to stay fast, so that I can work while a video is processed.

#### Acceptance Criteria

1. WHILE the Processor processes one or two videos, THE Asset Service SHALL answer each list, view, download and delete request in less than 300 ms

---

### Requirement 16: List the Assets of a Member

**User Story:** As a member, I want to see my assets, so that I can find a file.

#### Acceptance Criteria

1. WHEN a member asks for the list, THE Asset Service SHALL answer with the assets that the member owns, the newest first, with their names and statuses
2. WHEN a member asks for the list, THE Asset Service SHALL leave out each asset of another member
3. WHEN a member who owns no asset asks for the list, THE Asset Service SHALL answer with an empty list
4. WHEN a member owns 51 assets, THE Asset Service SHALL answer with the 50 newest and a way to get the next page
5. WHEN a member asks for the next page, THE Asset Service SHALL answer with the remaining asset only

---

### Requirement 17: View or Download a Ready Asset

**User Story:** As an owner, I want to view and download my asset, so that I can use the file.

#### Acceptance Criteria

1. WHEN the owner asks to view a `ready` asset, THE Asset Service SHALL answer with a link that shows the processed copy in the browser
2. WHEN the owner asks to download a `ready` asset, THE Asset Service SHALL answer with a link that downloads the processed copy
3. WHEN the owner downloads an asset, THE link SHALL give the name without its extension, plus `.webp` for an image or `.mp4` for a video: `photo.png` gives `photo.webp`

---

### Requirement 18: Expire a Link After 15 Minutes

**User Story:** As an owner, I want a link to stop working, so that a lost link does not give my file.

#### Acceptance Criteria

1. WHEN 899 seconds have passed since a link was issued, THE link SHALL give the processed copy
2. WHEN exactly 900 seconds have passed since a link was issued, THE link SHALL give the processed copy
3. IF 901 seconds or more have passed since a link was issued, THEN THE link SHALL give no file
4. WHEN the link of an open asset has expired, THE Dashboard SHALL ask the Asset Service for a new link

---

### Requirement 19: Refuse View of an Unready Asset

**User Story:** As an owner, I want a clear answer for an asset without a copy, so that I know what to do.

#### Acceptance Criteria

1. IF the owner asks to view or download an asset with the status `processing`, THEN THE Asset Service SHALL answer 409 with the message `Asset is not ready.`
2. IF the owner asks to view or download an asset with the status `failed`, THEN THE Asset Service SHALL answer 409 with the message `Asset processing failed.`
3. IF the Asset Service refuses a view or download for the status, THEN THE Asset Service SHALL keep the asset unchanged

---

### Requirement 20: Confirm a Delete

**User Story:** As an owner, I want to confirm a delete, so that one wrong click does not lose a file.

#### Acceptance Criteria

1. WHEN the owner clicks delete on an asset, THE Dashboard SHALL ask the owner to confirm before it sends the delete
2. IF the owner cancels the confirmation, THEN THE Dashboard SHALL send no delete and keep the asset unchanged

---

### Requirement 21: Delete an Asset for Good

**User Story:** As an owner, I want a delete to remove everything, so that no copy of the file stays.

#### Acceptance Criteria

1. WHEN the owner deletes a `ready` or `failed` asset, THE Asset Service SHALL answer 204 and leave no object of the asset in the Bucket
2. WHEN an asset is deleted, THE Asset Service SHALL leave it out of the list and answer each later view, download or delete as for an unknown id
3. WHEN an asset is deleted, THE links that were issued for it before SHALL give no file

---

### Requirement 22: Delete an Asset During Processing

**User Story:** As an owner, I want to delete an asset that is not finished, so that I do not wait for a file I do not want.

#### Acceptance Criteria

1. WHEN the owner deletes an asset in processing, THE Processor SHALL stop the processing of that asset
2. WHEN the owner deletes an asset that waits for its turn, THE Processor SHALL never process it
3. WHEN the owner deletes an asset in processing or waiting, THE Asset Service SHALL leave no object of the asset in the Bucket and no original

---

### Requirement 23: Refuse an Action Without the Bucket

**User Story:** As an owner, I want a clear message when storage is down, so that I try again later.

#### Acceptance Criteria

1. IF the Bucket does not answer during a view, download or delete, THEN THE Asset Service SHALL answer 503 with the message `Storage is not available. Try again later.`
2. IF the Asset Service refuses an action because the Bucket does not answer, THEN THE Asset Service SHALL keep the asset, its status and its processed copy unchanged

---

### Requirement 24: Identify the Member From the Session Cookie

**User Story:** As a member, I want the app to know me from my sign-in, so that I see my own assets.

#### Acceptance Criteria

1. WHEN a request has a session cookie with a correct signature and an expiry time later than now, THE Asset Service SHALL act for the member id of the cookie
2. THE Asset Service SHALL check the signature with the secret that it shares with the other project

---

### Requirement 25: Refuse a Request Without a Valid Session

**User Story:** As a member, I want the app to refuse a request without my sign-in, so that nobody else acts for me.

#### Acceptance Criteria

1. IF a request has no session cookie, a cookie with a bad signature, or an expiry time of now or earlier, THEN THE Asset Service SHALL answer 401 with the message `Not signed in.`
2. IF the Asset Service answers 401, THEN THE Asset Service SHALL keep all assets unchanged and start no processing
3. IF a request has no valid session and another refusal also applies, THEN THE Asset Service SHALL give only the 401 answer
4. WHEN the Dashboard gets a 401 answer, THE Dashboard SHALL ask the member to sign in again with a link to the other project
5. IF the session cookie value is not in the form `<member_id>.<expires_at_unix>.<signature>`, THEN THE Asset Service SHALL answer 401 with the message `Not signed in.`

---

### Requirement 26: Hide the Assets of Other Members

**User Story:** As an owner, I want my assets hidden from other members, so that nobody learns that they exist.

#### Acceptance Criteria

1. IF a member asks to view, download or delete an asset that another member owns, THEN THE Asset Service SHALL answer 404 with the message `Asset not found.`
2. IF the Asset Service refuses a member for an asset of another member, THEN THE Asset Service SHALL keep that asset unchanged
3. IF the asset of another member has the status `processing` or `failed`, THEN THE Asset Service SHALL give the 404 answer, not the 409 answer

---

### Requirement 27: Refuse an Unknown Asset Id

**User Story:** As a member, I want a clear answer for a wrong id, so that I know the asset is not there.

#### Acceptance Criteria

1. IF a member asks to view, download or delete an asset id that does not exist, THEN THE Asset Service SHALL answer 404 with the message `Asset not found.`
2. IF the Asset Service refuses an unknown asset id, THEN THE Asset Service SHALL keep all assets unchanged

---

### Requirement 28: Use the Dashboard With the Keyboard

**User Story:** As a member who cannot use a mouse, I want to use the keyboard, so that I can do my work.

#### Acceptance Criteria

1. WHEN a member uses only the keyboard, THE Dashboard SHALL let the member upload, view, download and delete an asset
2. WHEN a member closes a view or a confirmation, THE Dashboard SHALL move the focus to the control that opened it

---

### Requirement 29: Remove an Upload That Stops

**User Story:** As a member, I want an upload that stops to go away, so that no part of a file stays.

#### Acceptance Criteria

1. WHILE less than 24 hours have passed since an upload started, THE Asset Service SHALL let the browser finish it
2. IF an upload is not complete 24 hours after its start, THEN THE Asset Service SHALL remove it and its file
