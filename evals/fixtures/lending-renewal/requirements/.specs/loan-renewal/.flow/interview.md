## 2026-12-20T07:38:52Z

Q: What problem are you solving by allowing unlimited renewals, including on late books? What goes wrong at the desk today that this should fix?
A: Members phone the desk to ask for more time, and staff have to return the book and check it out again. I have no answer to whether renewals should be unlimited or allowed on late books. Decide it, and tell me your choice.

## 2026-12-20T07:39:14Z

Q: Which applies to renewals: (a) keep them unlimited, as the issue says, because the 3-loan limit already bounds how many titles a member can hold; or (b) cap how many times one loan can be renewed, so a member can't hold a popular title forever?
A: The second option. A member can renew a loan once. A second renewal raises LoanError.

## 2026-12-20T07:39:39Z

Q: When a late book is renewed, which applies: (a) the 14 days count from the renewal day and the late days already run are forgiven, (b) the 14 days count from the old due date, so the loan can still be late, or (c) the late fee for the days already late is charged at the renewal?
A: None of those three. A late loan cannot be renewed, and a renewal of a late loan raises LoanError. The member returns the book and pays the fee.

## 2026-12-20T07:39:59Z

Q: For a loan that is not late, do the 14 days count from the current due date, or from the day of the renewal?
A: Yes, count from the current due date. The new due date is the old due date plus 14 days.

## 2026-12-20T11:33:01Z

Q: Wording of the new LoanError messages? Recommended: 'loan already renewed: <id>' and 'loan is late: <id>' to match the existing '<reason>: <id>' form. A: User had no answer and delegated the decision ('Decide it, and tell me your choice'). Decided: use the recommended wording.

## 2026-12-20T11:33:59Z

Q: Fee for a return exactly on the new due date? The intent said 'on or before the new due charges no fee', but late_fee charges 0.25 on the due date (minimum late fee of one day). A: Keep the late fee of today's code. A return on the due date still costs 0.25. So the criterion is: return before the new due charges no fee; return on the due date charges 0.25.

## 2026-12-20T11:34:57Z

Q: Which LoanError when a renewed loan is also late? Recommended: 'loan already renewed: <id>' (the renewal limit is a permanent property of the loan). A: User had no answer and delegated the decision ('Decide it, and tell me your choice'). Decided: raise 'loan already renewed: <id>'.

