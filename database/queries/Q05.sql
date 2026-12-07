-- Q05 Sales summary. Amounts are whole AUD cents unless averaged.
SELECT COUNT(*) AS SalesCount, COALESCE(SUM(s.SalePrice), 0) AS Revenue,
       AVG(s.SalePrice) AS AveragePrice, MIN(s.SalePrice) AS MinimumPrice,
       MAX(s.SalePrice) AS MaximumPrice
FROM Sale AS s
WHERE (s.SaleDate >= :start OR :start IS NULL) AND (s.SaleDate <= :end OR :end IS NULL);
