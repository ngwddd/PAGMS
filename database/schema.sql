-- PAGMS Part A V1.0: six STRICT tables, 32 fields. Monetary values are AUD cents.

CREATE TABLE Artist (
    ArtistID INTEGER PRIMARY KEY NOT NULL CHECK (ArtistID > 0),
    FirstName TEXT NOT NULL
        CHECK (FirstName = trim(FirstName, char(9,10,11,12,13,32)) AND length(FirstName) BETWEEN 1 AND 100 AND instr(FirstName, char(0)) = 0),
    LastName TEXT
        CHECK (LastName = trim(LastName, char(9,10,11,12,13,32)) AND length(LastName) BETWEEN 1 AND 100 AND instr(LastName, char(0)) = 0),
    Nationality TEXT
        CHECK (Nationality = trim(Nationality, char(9,10,11,12,13,32)) AND length(Nationality) BETWEEN 1 AND 80 AND instr(Nationality, char(0)) = 0),
    DateOfBirth TEXT
        CHECK (DateOfBirth IS NULL OR (DateOfBirth GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
            AND substr(DateOfBirth, 1, 4) <> '0000' AND date(DateOfBirth, '+0 days') IS DateOfBirth)),
    DateDeceased TEXT
        CHECK (DateDeceased IS NULL OR (DateDeceased GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
            AND substr(DateDeceased, 1, 4) <> '0000' AND date(DateDeceased, '+0 days') IS DateDeceased)),
    CHECK (DateDeceased >= DateOfBirth)
) STRICT;

CREATE TABLE ArtType (
    TypeID INTEGER PRIMARY KEY NOT NULL CHECK (TypeID > 0),
    TypeName TEXT NOT NULL COLLATE NOCASE UNIQUE
        CHECK (TypeName = trim(TypeName, char(9,10,11,12,13,32)) AND length(TypeName) BETWEEN 1 AND 50 AND instr(TypeName, char(0)) = 0)
) STRICT;

CREATE TABLE Artwork (
    ArtID INTEGER PRIMARY KEY NOT NULL CHECK (ArtID > 0),
    Title TEXT NOT NULL
        CHECK (Title = trim(Title, char(9,10,11,12,13,32)) AND length(Title) BETWEEN 1 AND 255 AND instr(Title, char(0)) = 0),
    ArtistID INTEGER NOT NULL REFERENCES Artist(ArtistID) ON UPDATE RESTRICT ON DELETE RESTRICT,
    TypeID INTEGER NOT NULL REFERENCES ArtType(TypeID) ON UPDATE RESTRICT ON DELETE RESTRICT
) STRICT;

CREATE TABLE Customer (
    CustomerID INTEGER PRIMARY KEY NOT NULL CHECK (CustomerID > 0),
    FirstName TEXT
        CHECK (FirstName = trim(FirstName, char(9,10,11,12,13,32)) AND length(FirstName) BETWEEN 1 AND 100 AND instr(FirstName, char(0)) = 0),
    LastName TEXT
        CHECK (LastName = trim(LastName, char(9,10,11,12,13,32)) AND length(LastName) BETWEEN 1 AND 100 AND instr(LastName, char(0)) = 0),
    Street TEXT
        CHECK (Street = trim(Street, char(9,10,11,12,13,32)) AND length(Street) BETWEEN 1 AND 150 AND instr(Street, char(0)) = 0),
    City TEXT
        CHECK (City = trim(City, char(9,10,11,12,13,32)) AND length(City) BETWEEN 1 AND 80 AND instr(City, char(0)) = 0),
    State TEXT
        CHECK (State = trim(State, char(9,10,11,12,13,32)) AND length(State) BETWEEN 1 AND 80 AND instr(State, char(0)) = 0),
    PostCode TEXT
        CHECK (PostCode = trim(PostCode, char(9,10,11,12,13,32)) AND length(PostCode) BETWEEN 1 AND 20 AND instr(PostCode, char(0)) = 0),
    Country TEXT
        CHECK (Country = trim(Country, char(9,10,11,12,13,32)) AND length(Country) BETWEEN 1 AND 80 AND instr(Country, char(0)) = 0),
    PhoneNumber TEXT
        CHECK (PhoneNumber = trim(PhoneNumber, char(9,10,11,12,13,32)) AND length(PhoneNumber) BETWEEN 1 AND 30
            AND PhoneNumber GLOB '*[0-9]*' AND PhoneNumber NOT GLOB '*[^0-9 ()+-]*'
            AND instr(substr(PhoneNumber, 2), '+') = 0 AND instr(PhoneNumber, char(0)) = 0),
    Email TEXT NOT NULL COLLATE NOCASE UNIQUE
        CHECK (Email = trim(Email, char(9,10,11,12,13,32)) AND length(Email) BETWEEN 1 AND 254
            AND Email GLOB '?*@?*' AND Email NOT GLOB '*@*@*'
            AND instr(Email, ' ') = 0 AND instr(Email, char(0)) = 0),
    CHECK (Country COLLATE NOCASE NOT IN ('Australia', 'New Zealand')
           OR PostCode GLOB '[0-9][0-9][0-9][0-9]')
) STRICT;

CREATE TABLE Acquisition (
    AcquisitionID INTEGER PRIMARY KEY NOT NULL CHECK (AcquisitionID > 0),
    ArtID INTEGER NOT NULL REFERENCES Artwork(ArtID) ON UPDATE RESTRICT ON DELETE RESTRICT,
    AcquisitionDate TEXT NOT NULL
        CHECK (AcquisitionDate IS NULL OR (AcquisitionDate GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
            AND substr(AcquisitionDate, 1, 4) <> '0000' AND date(AcquisitionDate, '+0 days') IS AcquisitionDate)),
    AcquisitionCost INTEGER NOT NULL CHECK (AcquisitionCost > 0),
    AskingPrice INTEGER NOT NULL CHECK (AskingPrice BETWEEN 1000000 AND 1000000000)
) STRICT;

CREATE TABLE Sale (
    SaleID INTEGER PRIMARY KEY NOT NULL CHECK (SaleID > 0),
    AcquisitionID INTEGER NOT NULL UNIQUE REFERENCES Acquisition(AcquisitionID) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CustomerID INTEGER NOT NULL REFERENCES Customer(CustomerID) ON UPDATE RESTRICT ON DELETE RESTRICT,
    SaleDate TEXT NOT NULL
        CHECK (SaleDate IS NULL OR (SaleDate GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
            AND substr(SaleDate, 1, 4) <> '0000' AND date(SaleDate, '+0 days') IS SaleDate)),
    SalePrice INTEGER NOT NULL CHECK (SalePrice BETWEEN 1000000 AND 1000000000)
) STRICT;

CREATE INDEX Artwork_Artist ON Artwork(ArtistID);
CREATE INDEX Artwork_ArtType ON Artwork(TypeID);
CREATE INDEX Acquisition_ArtworkDate ON Acquisition(ArtID, AcquisitionDate);
CREATE INDEX Sale_Customer ON Sale(CustomerID);
CREATE INDEX Sale_Date ON Sale(SaleDate);

-- A new acquisition starts an open interval. Existing closed intervals must
-- end strictly before it starts.
CREATE TRIGGER Acquisition_NoOverlap BEFORE INSERT ON Acquisition
WHEN EXISTS (
    SELECT 1
    FROM Acquisition AS a LEFT JOIN Sale AS s USING (AcquisitionID)
    WHERE a.ArtID = NEW.ArtID
      AND (s.SaleID IS NULL OR s.SaleDate >= NEW.AcquisitionDate)
)
BEGIN
    SELECT RAISE(ABORT, 'Acquisition overlaps an existing holding period.');
END;

CREATE TRIGGER Sale_Chronology BEFORE INSERT ON Sale
WHEN NEW.SaleDate < (SELECT AcquisitionDate FROM Acquisition WHERE AcquisitionID = NEW.AcquisitionID)
BEGIN
    SELECT RAISE(ABORT, 'Sale date precedes acquisition date.');
END;

CREATE TRIGGER Acquisition_OnlyOpenPrice BEFORE UPDATE ON Acquisition
WHEN NEW.AcquisitionID <> OLD.AcquisitionID OR NEW.ArtID <> OLD.ArtID
  OR NEW.AcquisitionDate <> OLD.AcquisitionDate OR NEW.AcquisitionCost <> OLD.AcquisitionCost
  OR EXISTS (SELECT 1 FROM Sale WHERE AcquisitionID = OLD.AcquisitionID)
BEGIN
    SELECT RAISE(ABORT, 'Only an open acquisition asking price can be changed.');
END;

CREATE TRIGGER Acquisition_KeepSold BEFORE DELETE ON Acquisition
WHEN EXISTS (SELECT 1 FROM Sale WHERE AcquisitionID = OLD.AcquisitionID)
BEGIN
    SELECT RAISE(ABORT, 'Sold acquisitions are read-only.');
END;

CREATE TRIGGER Sale_KeepOnUpdate BEFORE UPDATE ON Sale
BEGIN
    SELECT RAISE(ABORT, 'Completed sales are read-only.');
END;

CREATE TRIGGER Sale_KeepOnDelete BEFORE DELETE ON Sale
BEGIN
    SELECT RAISE(ABORT, 'Completed sales are read-only.');
END;
