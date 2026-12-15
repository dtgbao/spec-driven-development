
## Q1
Q: What's going wrong today that makes you want holds, and what would be different for members and desk staff once they exist?
A: Members ring the desk every day to ask if a popular book is back. About 15 calls a day. The desk cannot give the next copy in a fair order, so whoever calls at the right moment gets it. I want the first person who asked to get the book.

## Q2
Q: When a held book is returned, should it be kept for the first member in the queue so that nobody else can check it out? If so, what happens if that member never comes to collect it?
A: Yes, keep it for the first member. 3 days, then it goes to the next one in the queue. Skip the test command step, the tool now reads it from exploration.md.

## Q3
Q: Should a member at the 3-loan limit still be able to place a hold? And when the held book comes back for them, should collecting it still be refused if they are at the limit?
A: Yes to both. Holds do not count toward the limit, and collecting a book uses the normal limit.

## Q4
Q: Which holds should be refused? A hold on a book that is on the shelf, a hold on a book you already have on loan, a second hold by the same member on the same book, and a hold on an ISBN that isn't in the catalog.
A: Yes, refuse all four.

## Q5
Q: When does the 3-day pickup window start and end? A: return day plus the 2 days after it (kept through 03-17 for a return on 03-15, passes on 03-18). B: 3 full days after the return day (passes 03-19).
A: Option A.

## Q6
Q: Can a member place a hold on a book that is being kept for another member? A: accept and add at end of queue (criterion 1.3). B: refuse with LoanError.
A: Option A.

## Q7 (analysis finding 1)
Q: What ends a pickup window, given the code has no clock? A: every call that reads hold state takes `today`; state is worked out from the return day and the 3-day windows; `place_hold` takes `today`. B: explicit expiry call each day.
A: A.

## Q8 (analysis finding 2)
Q: What if a call carries a `today` earlier than a previous call? A: queue order is call order; a checkout dated before the window raises LoanError. B: queue order by date; early checkout allowed.
A: A.
