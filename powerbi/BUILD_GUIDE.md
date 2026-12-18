# Power BI build guide

Author: Chitrang

This package is generated and NOT verified. Open `PolishBankruptcy.pbip` in Power BI Desktop and save a `.pbix` yourself. No `.pbix` file is included.

The five source files are separate forecasting cases. Do not treat the stacked rows as one firm panel.

## Relationships

- fact_statements[horizon] to dim_horizon[horizon]
- fact_statements[leverage_band] to dim_leverage[leverage_band]

## Executive Summary

Cards: Statements, Bankruptcy Rate, Bankrupt Firms, Horizon Gap. Column chart of horizon and bankruptcy rate. Slicers: horizon, leverage_band.

## Deep Dive

Matrix of horizon and leverage_band with statements, bankrupt firms and bankruptcy rate.

## Details

Table of statement_id, horizon, A2, A7, bankrupt.
