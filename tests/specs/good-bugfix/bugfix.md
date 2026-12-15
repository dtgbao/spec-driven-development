# Bugfix Requirements Document

## Introduction

A member who returns a book on its due date pays a late fee of 0.25. Three members complained this week. The fee must be 0.00, and the minimum fee for a late book stays.

### Reproduction Steps

1. Check out a book on 2026-03-01.
2. Return it on 2026-03-15.
3. The fee is 0.25.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN a member returns a book on its due date, THEN the system charges a late fee of 0.25

### Expected Behavior (Correct)

2.1 WHEN a member returns a book on its due date, THEN the system SHALL charge a late fee of 0.00

### Unchanged Behavior (Regression Prevention)

3.1 WHEN a member returns a book 3 days late, THEN the system SHALL CONTINUE TO charge 0.75
