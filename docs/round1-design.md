# Round 1 design trace

| Frozen relationship | SQLite representation |
| --- | --- |
| Artist to Artwork | Artwork.ArtistID, required restrictive FK |
| ArtType to Artwork | Artwork.TypeID, required restrictive FK |
| Artwork to Acquisition | Acquisition.ArtID, required restrictive FK |
| Customer to Sale | Sale.CustomerID, required restrictive FK |
| Acquisition to Sale | Sale.AcquisitionID, required restrictive FK with UNIQUE |
| Unique category and registered email | ArtType.TypeName and Customer.Email, UNIQUE with NOCASE and Unicode service checks |

No change to the frozen six entities, 32 fields, optionality or cardinality. The
indexes support reference checks and date filters. STRICT types, CHECK and
triggers implement the dictionary and holding-period rules. The SQL schema uses
the listed field names and text lengths from the frozen data dictionary.

| Number | Evidence source | Tables |
| --- | --- | --- |
| Q01 | database/queries/Q01.sql | Artwork, Artist, ArtType |
| Q02 | database/queries/Q02.sql | Artist |
| Q03 | database/queries/Q03.sql | Customer |
| Q04 | database/queries/Q04.sql | Acquisition, Artwork, Artist, ArtType, Sale |
| Q05 | database/queries/Q05.sql | Sale |
| Q06 | database/queries/Q06.sql | Acquisition, Sale |
| Q07 | database/queries/Q07.sql | Sale, Acquisition, Artwork, Artist |
| Q08 | database/queries/Q08.sql | Sale, Acquisition, Artwork, ArtType |
| Q09 | database/queries/Q09.sql | Customer, Sale, Acquisition, Artwork |
| Q10 | database/queries/Q10.sql | Customer, Sale |
| Q11 | database/queries/Q11.sql | Sale, Acquisition, Artwork |
| Q12 | database/queries/Q12.sql | Artwork, Acquisition, Sale, Customer |
| Q13 | pagms/records.py, Records.create | All six |
| Q14 | pagms/records.py, Records.update | Artist, ArtType, Artwork, Customer, open Acquisition |
| Q15 | pagms/records.py, Records.delete | Unreferenced Artist, ArtType, Artwork, Customer and confirmed open Acquisition |
