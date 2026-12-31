-- 1. Funds per fund house
SELECT fund_house, COUNT(*) AS funds FROM dim_fund GROUP BY fund_house ORDER BY funds DESC;

-- 2. Average NAV per month (first fund in table)
SELECT substr(date,1,7) AS month, ROUND(AVG(nav),2) AS avg_nav FROM fact_nav WHERE amfi_code = (SELECT amfi_code FROM dim_fund LIMIT 1) GROUP BY month ORDER BY month LIMIT 12;

-- 3. Transactions by state
SELECT state, COUNT(*) AS n, SUM(amount_inr) AS total_inr FROM fact_transactions GROUP BY state ORDER BY total_inr DESC;

-- 4. Funds with expense ratio < 1%
SELECT scheme_name, expense_ratio_pct FROM dim_fund WHERE expense_ratio_pct < 1 ORDER BY expense_ratio_pct;

-- 5. Transaction type split
SELECT transaction_type, COUNT(*) AS n, SUM(amount_inr) AS total_inr FROM fact_transactions GROUP BY transaction_type;

-- 6. Average SIP amount by age group
SELECT age_group, ROUND(AVG(amount_inr),0) AS avg_sip FROM fact_transactions WHERE transaction_type='SIP' GROUP BY age_group ORDER BY age_group;

-- 7. T30 vs B30 total invested
SELECT city_tier, SUM(amount_inr) AS total_inr FROM fact_transactions GROUP BY city_tier;

-- 8. Top 5 funds by transaction value
SELECT d.scheme_name, SUM(t.amount_inr) AS total_inr FROM fact_transactions t JOIN dim_fund d ON d.amfi_code = t.amfi_code GROUP BY d.scheme_name ORDER BY total_inr DESC LIMIT 5;

-- 9. Date range of NAV data per fund (first 5)
SELECT amfi_code, MIN(date) AS first_date, MAX(date) AS last_date, COUNT(*) AS rows_ FROM fact_nav GROUP BY amfi_code LIMIT 5;

-- 10. Funds by risk category
SELECT risk_category, COUNT(*) AS funds FROM dim_fund GROUP BY risk_category;