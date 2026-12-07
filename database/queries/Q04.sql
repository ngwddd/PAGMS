-- Q04 Available artwork. Amounts are whole AUD cents unless averaged.
SELECT w.ArtID, w.Title, TRIM(ar.FirstName || ' ' || COALESCE(ar.LastName, '')) AS Artist, t.TypeName,
       a.AcquisitionID, a.AcquisitionDate, a.AskingPrice
FROM Acquisition AS a
JOIN Artwork AS w USING (ArtID)
JOIN Artist AS ar USING (ArtistID)
JOIN ArtType AS t USING (TypeID)
LEFT JOIN Sale AS s USING (AcquisitionID)
WHERE s.SaleID IS NULL
  AND (:min_price IS NULL OR a.AskingPrice >= :min_price)
  AND (:max_price IS NULL OR a.AskingPrice <= :max_price)
ORDER BY a.AskingPrice, w.ArtID;
