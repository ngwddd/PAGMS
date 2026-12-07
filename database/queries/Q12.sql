-- Q12 Artwork transaction history. Amounts are whole AUD cents unless averaged.
SELECT w.ArtID, w.Title, a.AcquisitionID, a.AcquisitionDate, a.AcquisitionCost,
       a.AskingPrice, s.SaleID, s.SaleDate, s.SalePrice, c.CustomerID,
       COALESCE(NULLIF(TRIM(COALESCE(c.FirstName, '') || ' ' || COALESCE(c.LastName, '')), ''), c.Email) AS Customer
FROM Artwork AS w
LEFT JOIN Acquisition AS a USING (ArtID)
LEFT JOIN Sale AS s USING (AcquisitionID)
LEFT JOIN Customer AS c USING (CustomerID)
WHERE w.ArtID = :id
ORDER BY a.AcquisitionDate, a.AcquisitionID;
