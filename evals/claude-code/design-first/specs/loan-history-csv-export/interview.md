
## Q1
Q: What is the CSV for? Who will use it, and what will they do with it?
A: The branch manager opens it in a spreadsheet at the end of each month to see which titles are borrowed most. Today the clerk copies the loans by hand.

## Q2
Q: Should the manager see the title in the CSV, or is the isbn enough? (title needs a second input, e.g. a Catalog)
A: Include the title. Yes, pass the catalog too. Keep the isbn.

## Q3
Q: How should an unreturned loan look in the CSV? What should the title cell show for an isbn the catalog doesn't know?
A: Both guesses are right. Empty returned and fee cells for an active loan. Empty title for an unknown isbn, and keep the row.

## Q4
Q: Which columns should the CSV have, and in what format? (guess: header; loan_id, member_id, isbn, title, start, due, returned, fee; ISO dates; fee 2 decimals; \r\n; order of loans)
A: Yes, use these columns, also member_id.

## Q5
Q: Guard text cells against spreadsheet formula injection, or write as-is? (guess: as-is, guard out of scope)
A: Agreed. Write them as they are. The formula guard is out of scope.
