## Report

## ✅ Approved

- ⚪ [P4-1] [Nit] Guard test duplicates test_late_return_fee
- ⚪ [P4-2] [Nit] renew copies the lookup guards of return_book

### ⚪ [P4-1] [Nit] Guard test duplicates test_late_return_fee
- **Description:** Possible Duplicated Code (smell baseline): test_unrenewed_loan_fee_uses_original_due_date has the same body as test_late_return_fee at tests/test_loans.py:26-28: check out on DAY, return on 2026-03-18, expect 0.75. TC-7 was already covered, so the suite now holds two copies of one case.
- **Impact:** A later change to the late fee rule needs the same edit in two tests, and the 14 tests check only 13 cases.
- **Recommended Fix:**
```diff
--- a/tests/test_loans.py
+++ b/tests/test_loans.py
@@ -26,9 +26,5 @@
-    def test_late_return_fee(self):
-        loan = self.library.checkout("m1", "isbn-1", DAY)
-        self.assertEqual(self.library.return_book(loan.id, date(2026, 3, 18)), Decimal("0.75"))
-
     def test_unrenewed_loan_fee_uses_original_due_date(self):
         loan = self.library.checkout("m1", "isbn-1", DAY)
         self.assertEqual(self.library.return_book(loan.id, date(2026, 3, 18)), Decimal("0.75"))
```
- **Decision:** won't fix: it is the proof test of the spec and the old test stays

### ⚪ [P4-2] [Nit] renew copies the lookup guards of return_book
- **Description:** Possible Duplicated Code (smell baseline): the first three statements of renew (lines 70-74: get the loan, raise on unknown, raise on returned) are the same AST as return_book lines 60-64. A shared private helper, for example `_active_loan(loan_id)`, would keep the two messages in one place.
- **Impact:** If one of the guards or messages changes later, it must change in two places, or renew and return_book drift apart.
- **Recommended Fix:**
```diff
--- a/src/lending/loans.py
+++ b/src/lending/loans.py
@@ -59,9 +59,14 @@
-    def return_book(self, loan_id: int, today: date) -> Decimal:
+    def _active_loan(self, loan_id: int) -> Loan:
         loan = self._loans.get(loan_id)
         if loan is None:
             raise LoanError(f"unknown loan: {loan_id}")
         if loan.returned is not None:
             raise LoanError(f"loan already returned: {loan_id}")
+        return loan
+
+    def return_book(self, loan_id: int, today: date) -> Decimal:
+        loan = self._active_loan(loan_id)
         loan.returned = today
@@ -69,9 +74,5 @@
     def renew(self, loan_id: int) -> Loan:
-        loan = self._loans.get(loan_id)
-        if loan is None:
-            raise LoanError(f"unknown loan: {loan_id}")
-        if loan.returned is not None:
-            raise LoanError(f"loan already returned: {loan_id}")
+        loan = self._active_loan(loan_id)
         if loan.renewals >= MAX_RENEWALS:
```
- **Decision:** fix, in task 4
