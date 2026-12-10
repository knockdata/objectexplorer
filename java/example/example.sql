-- Spark SQL on a workbook's sheet and a CSV inside a zip, through ObjectExplorer.
-- `!/` steps inside: a sheet of a workbook, a file of an archive.

SELECT * FROM `./data/customers.xlsx!/Customers`;

SELECT * FROM `./data/orders-2026.zip!/q4/orders.csv`;

SELECT c.name, count(*) AS orders, sum(o.amount) AS total
FROM `./data/orders-2026.zip!/q4/orders.csv` o
JOIN `./data/customers.xlsx!/Customers` c ON o.customer_id = c.id
GROUP BY c.name
ORDER BY total DESC;
