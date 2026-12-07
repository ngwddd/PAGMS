-- Q01 Artwork search. Amounts are whole AUD cents unless averaged.
SELECT w.ArtID, w.Title, ar.ArtistID, TRIM(ar.FirstName || ' ' || COALESCE(ar.LastName, '')) AS Artist,
       t.TypeID, t.TypeName
FROM Artwork AS w
JOIN Artist AS ar USING (ArtistID)
JOIN ArtType AS t USING (TypeID)
WHERE instr(fold(w.Title), :title) > 0
  AND instr(fold(TRIM(ar.FirstName || ' ' || COALESCE(ar.LastName, ''))), :artist) > 0
  AND instr(fold(t.TypeName), :type) > 0
  AND (:artist_id IS NULL OR ar.ArtistID = :artist_id)
ORDER BY fold(w.Title), w.ArtID;
