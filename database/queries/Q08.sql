-- Q08 Sales by current art type. Amounts are whole AUD cents unless averaged.
SELECT t.TypeID, t.TypeName, COUNT(*) AS SalesCount,
       SUM(s.SalePrice) AS Revenue, AVG(s.SalePrice) AS AveragePrice
FROM Sale AS s
JOIN Acquisition AS a USING (AcquisitionID)
JOIN Artwork AS w USING (ArtID)
JOIN ArtType AS t USING (TypeID)
WHERE (s.SaleDate >= :start OR :start IS NULL) AND (s.SaleDate <= :end OR :end IS NULL)
GROUP BY t.TypeID
ORDER BY Revenue DESC, t.TypeID;
