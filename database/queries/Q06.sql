-- Q06 Inventory valuation. Amounts are whole AUD cents unless averaged.
-- SUM_CENTS returns the exact total as text for the Python query adapter.
SELECT COUNT(*) AS AvailableCount,
       COALESCE(SUM_CENTS(a.AcquisitionCost), '0') AS InventoryCost,
       COALESCE(SUM(a.AskingPrice), 0) AS InventoryAsking
FROM Acquisition AS a LEFT JOIN Sale AS s USING (AcquisitionID)
WHERE s.SaleID IS NULL;
