-- Q07 Sales by current artist. Amounts are whole AUD cents unless averaged.
-- The per-sale margin fits int64. SUM_CENTS carries the full group margin as text.
SELECT ar.ArtistID, TRIM(ar.FirstName || ' ' || COALESCE(ar.LastName, '')) AS Artist,
       COUNT(*) AS SalesCount, SUM(s.SalePrice) AS Revenue,
       SUM_CENTS(s.SalePrice - a.AcquisitionCost) AS GrossProfit
FROM Sale AS s
JOIN Acquisition AS a USING (AcquisitionID)
JOIN Artwork AS w USING (ArtID)
JOIN Artist AS ar USING (ArtistID)
WHERE (s.SaleDate >= :start OR :start IS NULL) AND (s.SaleDate <= :end OR :end IS NULL)
GROUP BY ar.ArtistID
ORDER BY Revenue DESC, ar.ArtistID;
