SELECT o.orderkey, l.linenumber, o.orderdate, c.custkey,
       trim(c.name) AS name, c.acctbal, trim(n.name) AS nation,
       c.address, trim(c.phone) AS phone, c.comment,
       l.extendedprice * (1 - l.discount) AS returned_value
FROM customer c
JOIN orders o ON o.custkey = c.custkey
JOIN lineitem l ON l.orderkey = o.orderkey
JOIN nation n ON n.nationkey = c.nationkey
WHERE o.orderdate >= DATE '1993-10-01' AND o.orderdate < DATE '1994-01-01'
  AND upper(trim(l.returnflag)) = 'R'
  AND l.extendedprice >= 0 AND l.discount BETWEEN 0 AND 1
  AND nullif(trim(c.name), '') IS NOT NULL

