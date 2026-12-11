SELECT DISTINCT site FROM flights ORDER BY site;

SELECT date,site,booster FROM flights WHERE site LIKE "CCA%" ORDER BY date,time LIMIT 5;

SELECT SUM(mass),COUNT(*) FROM flights WHERE customer = "NASA (CRS)";

SELECT ROUND(AVG(mass),2),COUNT(*) FROM flights WHERE booster LIKE "F9 v1.1%";

SELECT date,booster FROM flights WHERE landing="Success (ground pad)" ORDER BY date LIMIT 1;

SELECT DISTINCT booster,mass FROM flights WHERE landing="Success (drone ship)" AND mass>4000 AND mass<6000 ORDER BY mass,booster;

SELECT mission,COUNT(*) AS n FROM flights GROUP BY mission ORDER BY n DESC,mission;

SELECT DISTINCT booster,mass FROM flights WHERE mass=(SELECT MAX(mass) FROM flights) ORDER BY booster;

SELECT date,booster,site,landing FROM flights WHERE date LIKE "2015-%" AND landing="Failure (drone ship)" ORDER BY date;

SELECT landing,COUNT(*) AS n FROM flights WHERE date BETWEEN "2010-06-04" AND "2017-03-20" GROUP BY landing ORDER BY n DESC,landing;

-- Landing success rate by site and overall. The denominator includes all records.

WITH labeled AS (
  SELECT site, CASE WHEN landing LIKE 'Success%' THEN 1 ELSE 0 END AS ok
  FROM flights
), counts AS (
  SELECT site, SUM(ok) AS successful, COUNT(*) AS records FROM labeled GROUP BY site
  UNION ALL
  SELECT 'All sites', SUM(ok), COUNT(*) FROM labeled
)
SELECT site, successful, records,
       ROUND(100.0 * successful / records, 2) AS landing_success_rate_pct
FROM counts
ORDER BY (site = 'All sites'), landing_success_rate_pct DESC, site;