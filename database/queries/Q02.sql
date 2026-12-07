-- Q02 Artist directory. Amounts are whole AUD cents unless averaged.
SELECT ar.ArtistID, ar.FirstName, ar.LastName, TRIM(ar.FirstName || ' ' || COALESCE(ar.LastName, '')) AS Artist,
       ar.Nationality, ar.DateOfBirth, ar.DateDeceased
FROM Artist AS ar
WHERE instr(fold(ar.Nationality), :nationality) > 0
ORDER BY fold(Artist), ar.ArtistID;
