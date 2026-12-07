-- Q11 Gross profit by acquisition. Amounts are whole AUD cents unless averaged.
SELECT w.ArtID, w.Title, a.AcquisitionID, a.AcquisitionCost,
       s.SaleID, s.SaleDate, s.SalePrice, s.SalePrice - a.AcquisitionCost AS GrossProfit
FROM Sale AS s
JOIN Acquisition AS a USING (AcquisitionID)
JOIN Artwork AS w USING (ArtID)
WHERE (s.SaleDate >= :start OR :start IS NULL) AND (s.SaleDate <= :end OR :end IS NULL)
ORDER BY s.SaleDate, s.SaleID;
