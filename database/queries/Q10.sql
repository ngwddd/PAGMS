-- Q10 Registered non-buyers. Amounts are whole AUD cents unless averaged.
SELECT c.CustomerID, COALESCE(NULLIF(TRIM(COALESCE(c.FirstName, '') || ' ' || COALESCE(c.LastName, '')), ''), c.Email) AS Customer, c.Email
FROM Customer AS c LEFT JOIN Sale AS s USING (CustomerID)
WHERE s.SaleID IS NULL
ORDER BY fold(Customer), c.CustomerID;
