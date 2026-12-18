# Data dictionary

Rows: 43,405
The five source files are separate forecasting cases. They are not one panel of the same firms.

| Column | Type | Meaning | Blank cells |
|---|---|---|---:|
| statement_id | integer | Row number after the five files are stacked. | 0 |
| horizon_years | integer | Years before the bankruptcy label. 5 comes from 1year.arff. 1 comes from 5year.arff. | 0 |
| A1 | number | Net profit / total assets. | 8 |
| A2 | number | Total liabilities / total assets. | 8 |
| A6 | number | Retained earnings / total assets. | 8 |
| A7 | number | EBIT / total assets. | 8 |
| A10 | number | Equity / total assets. | 8 |
| A29 | number | Logarithm of total assets. | 8 |
| bankrupt | integer | 1 if the firm went bankrupt in the forecasting window. | 0 |
| leverage_band | text | Band of A2. | 0 |
