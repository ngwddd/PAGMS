-- Q03 Customer search. Amounts are whole AUD cents unless averaged.
SELECT c.*, COALESCE(NULLIF(TRIM(COALESCE(c.FirstName, '') || ' ' || COALESCE(c.LastName, '')), ''), c.Email) AS Customer
FROM Customer AS c
WHERE instr(fold(COALESCE(NULLIF(TRIM(COALESCE(c.FirstName, '') || ' ' || COALESCE(c.LastName, '')), ''), c.Email)), :name) > 0
  AND instr(fold(c.Email), :email) > 0
  AND instr(fold(c.Country), :country) > 0
ORDER BY fold(Customer), c.CustomerID;
