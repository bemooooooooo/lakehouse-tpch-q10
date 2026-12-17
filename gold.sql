SELECT custkey, name, sum(returned_value) AS revenue, acctbal,
       nation, address, phone, comment
FROM silver
GROUP BY custkey, name, acctbal, nation, address, phone, comment
ORDER BY revenue DESC, custkey
LIMIT 20
