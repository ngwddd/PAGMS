-- Q06 Inventory valuation. Amounts are whole AUD cents unless averaged.
SELECT COUNT(*) AS AvailableCount,
       COALESCE(SUM(a.AcquisitionCost), 0) AS InventoryCost,
       COALESCE(SUM(a.AskingPrice), 0) AS InventoryAsking
FROM Acquisition AS a LEFT JOIN Sale AS s USING (AcquisitionID)
WHERE s.SaleID IS NULL;
