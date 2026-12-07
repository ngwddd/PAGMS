-- Q09 Customer purchase history. Amounts are whole AUD cents unless averaged.
SELECT c.CustomerID, COALESCE(NULLIF(TRIM(COALESCE(c.FirstName, '') || ' ' || COALESCE(c.LastName, '')), ''), c.Email) AS Customer, w.ArtID, w.Title,
       s.SaleID, s.SaleDate, s.SalePrice,
       CASE WHEN s.SaleID IS NULL THEN 'No purchases yet' END AS Status
FROM Customer AS c
LEFT JOIN Sale AS s USING (CustomerID)
LEFT JOIN Acquisition AS a USING (AcquisitionID)
LEFT JOIN Artwork AS w USING (ArtID)
WHERE c.CustomerID = :id
ORDER BY s.SaleDate DESC, s.SaleID DESC;
