"""Clean Polish company ratios and write the portfolio artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
INK = "243B53"
FEATURES = ["A1", "A2", "A6", "A7", "A10", "A29"]


def read_arff(path: Path) -> pd.DataFrame:
    lines = path.read_text(encoding="latin-1").splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip().lower() == "@data")
    rows = []
    for line in lines[start + 1 :]:
        if not line.strip() or line.startswith("%"):
            continue
        rows.append([None if cell.strip() == "?" else cell.strip() for cell in line.split(",")])
    cols = [f"A{i}" for i in range(1, 65)] + ["bankrupt"]
    df = pd.DataFrame(rows, columns=cols)
    for col in cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def load() -> pd.DataFrame:
    frames = []
    for year in range(1, 6):
        df = read_arff(ROOT / "data" / "raw" / f"{year}year.arff")
        df["file_year"] = year
        df["horizon_years"] = 6 - year
        df["horizon"] = f"{6 - year} year" if 6 - year == 1 else f"{6 - year} years"
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    out.insert(0, "statement_id", range(1, len(out) + 1))
    out["leverage_band"] = pd.cut(out["A2"], bins=[-10, 0.4, 0.7, 100], labels=["leverage under 0.40", "leverage 0.40 to 0.70", "leverage over 0.70"]).astype(str)
    out["leverage_band"] = out["leverage_band"].replace("nan", "leverage missing")
    out.loc[out["A2"].isna() | out["leverage_band"].isna(), "leverage_band"] = "leverage missing"
    return out


def insights(df: pd.DataFrame) -> dict:
    near = df[df["horizon_years"] == 1]
    far = df[df["horizon_years"] == 5]
    x_train, x_test, y_train, y_test = train_test_split(near[FEATURES], near["bankrupt"], test_size=0.25, random_state=42, stratify=near["bankrupt"])
    pipe = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
        ("model", LogisticRegression(max_iter=500, class_weight="balanced")),
    ])
    pipe.fit(x_train, y_train)
    auc = float(roc_auc_score(y_test, pipe.predict_proba(x_test)[:, 1]))
    by_horizon = (
        df.groupby("horizon_years")
        .agg(statements=("bankrupt", "size"), bankrupt=("bankrupt", "sum"), rate=("bankrupt", "mean"))
        .round(4)
        .to_dict(orient="index")
    )
    return {
        "rows": int(len(df)),
        "bankrupt": int(df["bankrupt"].sum()),
        "rate": float(df["bankrupt"].mean()),
        "near_rows": int(len(near)),
        "near_bankrupt": int(near["bankrupt"].sum()),
        "near_rate": float(near["bankrupt"].mean()),
        "far_rows": int(len(far)),
        "far_bankrupt": int(far["bankrupt"].sum()),
        "far_rate": float(far["bankrupt"].mean()),
        "leverage_bankrupt": float(near.loc[near["bankrupt"] == 1, "A2"].median()),
        "leverage_ok": float(near.loc[near["bankrupt"] == 0, "A2"].median()),
        "ebit_bankrupt": float(near.loc[near["bankrupt"] == 1, "A7"].median()),
        "ebit_ok": float(near.loc[near["bankrupt"] == 0, "A7"].median()),
        "missing_cells": int(df[[f"A{i}" for i in range(1, 65)]].isna().sum().sum()),
        "model_auc": auc,
        "model_holdout_rows": int(len(y_test)),
        "by_horizon": {str(key): value for key, value in by_horizon.items()},
    }


def write_dictionary(df: pd.DataFrame) -> None:
    text = f"""# Data dictionary

Rows: {len(df):,}
The five source files are separate forecasting cases. They are not one panel of the same firms.

| Column | Type | Meaning | Blank cells |
|---|---|---|---:|
| statement_id | integer | Row number after the five files are stacked. | 0 |
| horizon_years | integer | Years before the bankruptcy label. 5 comes from 1year.arff. 1 comes from 5year.arff. | 0 |
| A1 | number | Net profit / total assets. | {int(df['A1'].isna().sum())} |
| A2 | number | Total liabilities / total assets. | {int(df['A2'].isna().sum())} |
| A6 | number | Retained earnings / total assets. | {int(df['A6'].isna().sum())} |
| A7 | number | EBIT / total assets. | {int(df['A7'].isna().sum())} |
| A10 | number | Equity / total assets. | {int(df['A10'].isna().sum())} |
| A29 | number | Logarithm of total assets. | {int(df['A29'].isna().sum())} |
| bankrupt | integer | 1 if the firm went bankrupt in the forecasting window. | {int(df['bankrupt'].isna().sum())} |
| leverage_band | text | Band of A2. | 0 |
"""
    (ROOT / "docs" / "data_dictionary.md").write_text(text, encoding="utf-8")


def style_header(ws, cols):
    for col in range(1, cols + 1):
        cell = ws.cell(1, col)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=INK)
        cell.alignment = Alignment(vertical="center")


def write_excel(view: pd.DataFrame) -> None:
    wb = Workbook()
    wb.properties.creator = "Chitrang"
    wb.properties.lastModifiedBy = "Chitrang"
    wb.properties.title = "Polish bankruptcy analytics"
    cover = wb.active
    cover.title = "Cover"
    cover["A1"] = "Polish company bankruptcy"
    cover["A1"].font = Font(name="Calibri", size=22, bold=True, color=INK)
    cover["A3"] = "Author: Chitrang"
    cover["A4"] = "Each row is one financial statement. The five source files are separate forecasting cases."
    cover["A5"] = "Pivot tables and slicers are not created by this workbook. Add them in Excel if you want them."
    cover.column_dimensions["A"].width = 100
    raw_ws = wb.create_sheet("Raw Data")
    for row in dataframe_to_rows(view, index=False, header=True):
        raw_ws.append(row)
    style_header(raw_ws, view.shape[1])
    raw_ws.add_table(Table(displayName="RawStatements", ref=f"A1:I{len(view)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    clean = wb.create_sheet("Cleaned Data")
    for row in dataframe_to_rows(view.drop(columns=["high_leverage"]), index=False, header=True):
        clean.append(row)
    clean.cell(1, 9, "high_leverage")
    style_header(clean, 9)
    for i in range(2, len(view) + 2):
        clean.cell(i, 9, f'=IF(C{i}="", "", IF(C{i}>0.7,1,0))')
    clean.add_table(Table(displayName="CleanStatements", ref=f"A1:I{len(view)+1}", tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    dictionary = wb.create_sheet("Data Dictionary")
    dictionary.append(["Column", "Meaning"])
    style_header(dictionary, 2)
    for col, meaning in (
        ("statement_id", "Statement row"),
        ("horizon", "Years before the bankruptcy label"),
        ("A2", "Total liabilities / total assets"),
        ("A7", "EBIT / total assets"),
        ("bankrupt", "1 if the firm went bankrupt"),
        ("high_leverage", "Formula: 1 when A2 is above 0.70"),
    ):
        dictionary.append([col, meaning])
    lists = wb.create_sheet("Lists")
    horizons = ["All"] + sorted(view["horizon"].unique())
    for i, value in enumerate(horizons, start=2):
        lists.cell(i, 1, value)
    lists.sheet_state = "hidden"
    calc = wb.create_sheet("Calculations")
    horizon = 'IF(Dashboard!$B$2="All",CleanStatements[horizon],Dashboard!$B$2)'
    match = f"(CleanStatements[horizon]={horizon})"
    calc["A5"] = "Statements"
    calc["B5"] = f"=SUMPRODUCT({match})"
    calc["A6"] = "Bankrupt"
    calc["B6"] = f"=SUMPRODUCT((CleanStatements[bankrupt])*{match})"
    calc["A7"] = "Bankruptcy rate"
    calc["B7"] = "=IF(B5=0,NA(),B6/B5)"
    calc["B7"].number_format = "0.0%"
    dash = wb.create_sheet("Dashboard", 1)
    dash["A1"] = "Bankruptcy risk"
    dash["A1"].font = Font(name="Calibri", size=20, bold=True, color=INK)
    dash["A2"] = "Horizon"
    dash["B2"] = "All"
    dash["A5"] = "Statements"
    dash["B5"] = "=Calculations!B5"
    dash["A6"] = "Bankruptcy rate"
    dash["B6"] = "=Calculations!B7"
    dash["B6"].number_format = "0.0%"
    dash["A7"] = "Bankrupt firms"
    dash["B7"] = "=Calculations!B6"
    dv = DataValidation(type="list", formula1=f"=Lists!$A$2:$A${1+len(horizons)}", allow_blank=False)
    dash.add_data_validation(dv)
    dv.add(dash["B2"])
    dash["A9"] = "Horizon"
    dash["B9"] = "Statements"
    for i, name in enumerate(sorted(view["horizon"].unique()), start=10):
        dash.cell(i, 1, name)
        dash.cell(i, 2, f'=COUNTIF(CleanStatements[horizon],A{i})')
    chart = BarChart()
    chart.title = "Statements by horizon"
    data = Reference(dash, min_col=2, min_row=9, max_row=9 + len(horizons) - 1)
    cats = Reference(dash, min_col=1, min_row=10, max_row=9 + len(horizons) - 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    dash.add_chart(chart, "D9")
    dash.conditional_formatting.add(f"B10:B{9+len(horizons)-1}", ColorScaleRule(start_type="min", start_color="E7EEF4", mid_type="percentile", mid_value=50, mid_color="8AA0B5", end_type="max", end_color="243B53"))
    dash["A18"] = "Built by Chitrang"
    dash.column_dimensions["A"].width = 24
    dash.sheet_view.showGridLines = False
    wb.save(ROOT / "excel" / "polish-bankruptcy-analytics.xlsx")


def write_powerbi(view: pd.DataFrame) -> None:
    csv_dir = ROOT / "powerbi" / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    view.to_csv(csv_dir / "fact_statements.csv", index=False)
    horizons = pd.DataFrame({"horizon": sorted(view["horizon"].unique())})
    horizons.insert(0, "horizon_key", range(1, len(horizons) + 1))
    horizons.to_csv(csv_dir / "dim_horizon.csv", index=False)
    bands = pd.DataFrame({"leverage_band": sorted(view["leverage_band"].unique())})
    bands.insert(0, "band_key", range(1, len(bands) + 1))
    bands.to_csv(csv_dir / "dim_leverage.csv", index=False)
    (ROOT / "powerbi" / "measures.dax").write_text("""# Bankruptcy measures
# Author: Chitrang

Statements = COUNTROWS ( fact_statements )
Bankrupt Firms = CALCULATE ( [Statements], fact_statements[bankrupt] = 1 )
Bankruptcy Rate = DIVIDE ( [Bankrupt Firms], [Statements] )
One Year Rate = CALCULATE ( [Bankruptcy Rate], fact_statements[horizon] = "1 year" )
Five Year Rate = CALCULATE ( [Bankruptcy Rate], fact_statements[horizon] = "5 years" )
Horizon Gap = [One Year Rate] - [Five Year Rate]
Median Leverage = MEDIAN ( fact_statements[A2] )
Median EBIT Margin = MEDIAN ( fact_statements[A7] )
High Leverage Statements = CALCULATE ( [Statements], fact_statements[high_leverage] = 1 )
High Leverage Rate = DIVIDE ( [High Leverage Statements], [Statements] )
Share of Statements = DIVIDE ( [Statements], CALCULATE ( [Statements], ALLSELECTED ( fact_statements ) ) )
Horizon Rank = RANKX ( ALLSELECTED ( dim_horizon ), [Bankruptcy Rate], , DESC, DENSE )
Operating Firms = [Statements] - [Bankrupt Firms]
""", encoding="utf-8")
    (ROOT / "powerbi" / "theme.json").write_text(json.dumps({"name": "Chitrang Bankruptcy", "dataColors": ["#243B53", "#B45309", "#0F6E56", "#9B2226", "#1D4E89", "#5C4D3C"], "background": "#F5F7F8", "foreground": "#1B242C", "tableAccent": "#243B53"}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "PolishBankruptcy.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": "PolishBankruptcy.Report"}}], "settings": {}}, indent=2), encoding="utf-8")
    report = ROOT / "powerbi" / "PolishBankruptcy.Report"
    model = ROOT / "powerbi" / "PolishBankruptcy.SemanticModel"
    (report / "definition" / "pages").mkdir(parents=True, exist_ok=True)
    (model / "definition" / "tables").mkdir(parents=True, exist_ok=True)
    (report / "definition.pbir").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": "../PolishBankruptcy.SemanticModel"}}}, indent=2), encoding="utf-8")
    (model / "definition.pbism").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}}, indent=2), encoding="utf-8")
    (model / "definition" / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n\n\tmodel Model\n\t\tculture: en-US\n\t\tdefaultPowerBIDataSourceVersion: powerBI_V3\n", encoding="utf-8")
    (model / "definition" / "model.tmdl").write_text("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\nref table fact_statements\nref table dim_horizon\nref table dim_leverage\n", encoding="utf-8")

    def table_tmdl(name, columns, csv_name):
        lines = [f"table {name}", ""]
        for col, dtype in columns:
            lines += [f"\tcolumn {col}", f"\t\tdataType: {dtype}", f"\t\tsourceColumn: {col}", ""]
        path = str(csv_dir / csv_name).replace("\\", "\\\\")
        lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\tlet", f'\t\t\t\tSource = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),', "\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])", "\t\t\tin", "\t\t\t\tPromoted", ""]
        return "\n".join(lines)

    (model / "definition" / "tables" / "fact_statements.tmdl").write_text(table_tmdl("fact_statements", [("statement_id", "int64"), ("horizon", "string"), ("A2", "double"), ("A7", "double"), ("A1", "double"), ("A10", "double"), ("bankrupt", "int64"), ("leverage_band", "string"), ("high_leverage", "int64")], "fact_statements.csv") + "\n\tmeasure Statements = COUNTROWS(fact_statements)\n\tmeasure Bankruptcy Rate = DIVIDE(CALCULATE(COUNTROWS(fact_statements), fact_statements[bankrupt] = 1), COUNTROWS(fact_statements))\n", encoding="utf-8")
    (model / "definition" / "tables" / "dim_horizon.tmdl").write_text(table_tmdl("dim_horizon", [("horizon_key", "int64"), ("horizon", "string")], "dim_horizon.csv"), encoding="utf-8")
    (model / "definition" / "tables" / "dim_leverage.tmdl").write_text(table_tmdl("dim_leverage", [("band_key", "int64"), ("leverage_band", "string")], "dim_leverage.csv"), encoding="utf-8")
    (model / "definition" / "relationships.tmdl").write_text("relationship horizon\n\tfromColumn: fact_statements.horizon\n\ttoColumn: dim_horizon.horizon\n\nrelationship leverage\n\tfromColumn: fact_statements.leverage_band\n\ttoColumn: dim_leverage.leverage_band\n", encoding="utf-8")
    pages = report / "definition" / "pages"
    (pages / "pages.json").write_text(json.dumps({"pageOrder": ["executive", "deepdive", "details"], "activePageName": "executive"}, indent=2), encoding="utf-8")
    for name, display in (("executive", "Executive Summary"), ("deepdive", "Deep Dive"), ("details", "Details")):
        page_dir = pages / name
        page_dir.mkdir(exist_ok=True)
        (page_dir / "page.json").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json", "name": name, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2), encoding="utf-8")
    (report / "definition" / "version.json").write_text(json.dumps({"version": "2.0.0"}, indent=2), encoding="utf-8")
    (report / "definition" / "report.json").write_text(json.dumps({"themeCollection": {"baseTheme": {"name": "CY24SU10"}}}, indent=2), encoding="utf-8")
    (ROOT / "powerbi" / "BUILD_GUIDE.md").write_text("""# Power BI build guide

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
""", encoding="utf-8")


def main() -> None:
    df = load()
    info = insights(df)
    view = df[["statement_id", "horizon", "A2", "A7", "A1", "A10", "bankrupt", "leverage_band"]].copy()
    view["high_leverage"] = (view["A2"] > 0.7).astype(int)
    view.loc[view["A2"].isna(), "high_leverage"] = 0
    clean = df[["statement_id", "horizon", "horizon_years", "A1", "A2", "A6", "A7", "A10", "A29", "bankrupt", "leverage_band"]].copy()
    clean.to_csv(ROOT / "data" / "clean" / "polish_statements_clean.csv", index=False)
    (ROOT / "docs" / "insights.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    write_dictionary(df)
    write_excel(view)
    write_powerbi(view)
    payload_rows = json.loads(view.to_json(orient="records"))
    payload = {
        "rows": payload_rows,
        "insights": {key: info[key] for key in ["rows", "bankrupt", "rate", "near_rate", "far_rate", "near_rows", "far_rows", "leverage_bankrupt", "leverage_ok", "ebit_bankrupt", "ebit_ok", "model_auc"]},
    }
    (ROOT / "dashboard" / "data" / "statements.json").write_text(json.dumps(payload), encoding="utf-8")
    print(json.dumps({k: info[k] for k in ["rows", "rate", "near_rate", "far_rate", "model_auc", "leverage_bankrupt", "leverage_ok"]}, indent=2))


if __name__ == "__main__":
    main()
