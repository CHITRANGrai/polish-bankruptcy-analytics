"""Write and execute the Polish bankruptcy notebook."""
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
nb = new_notebook()
nb.metadata["authors"] = [{"name": "Chitrang"}]
nb.cells = [
    new_markdown_cell("""# Polish company bankruptcy

Author: Chitrang

## Business problem

A credit team needs to see which Polish company statements later belong to a bankrupt firm, and how the rate changes from a 5-year forecast to a 1-year forecast.

## Cleaning

Each ARFF file is a separate forecasting case. Missing values are stored as `?` and kept. The five files are stacked with a horizon label. They are not one panel of the same firms."""),
    new_code_cell("""import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

df = pd.read_csv("data/clean/polish_statements_clean.csv")
print(len(df), int(df["bankrupt"].sum()), round(df["bankrupt"].mean(), 4))
print(df.groupby("horizon_years")["bankrupt"].agg(["count", "sum", "mean"]).round(4))
near = df[df["horizon_years"] == 1]
print("leverage", round(near.loc[near["bankrupt"] == 1, "A2"].median(), 3), round(near.loc[near["bankrupt"] == 0, "A2"].median(), 3))
print("ebit", round(near.loc[near["bankrupt"] == 1, "A7"].median(), 3), round(near.loc[near["bankrupt"] == 0, "A7"].median(), 3))
print("missing", int(df[["A1", "A2", "A6", "A7", "A10", "A29"]].isna().sum().sum()))"""),
    new_markdown_cell("## Model\n\nThe model uses the 1-year file only. Missing ratios are filled with the training median."),
    new_code_cell("""features = ["A1", "A2", "A6", "A7", "A10", "A29"]
x_train, x_test, y_train, y_test = train_test_split(near[features], near["bankrupt"], test_size=0.25, random_state=42, stratify=near["bankrupt"])
pipe = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler()), ("model", LogisticRegression(max_iter=500, class_weight="balanced"))])
pipe.fit(x_train, y_train)
print(len(y_test), round(roc_auc_score(y_test, pipe.predict_proba(x_test)[:, 1]), 4))"""),
    new_markdown_cell("""## Business impact

Review high leverage and negative operating profit first on the 1-year book. The bankruptcy rate is higher one year out than five years out, and those two files are different samples. The model can rank statements. It is not a substitute for a credit review."""),
]
path = ROOT / "notebooks" / "analysis.ipynb"
nbformat.write(nb, path)
client = NotebookClient(nb, timeout=180, kernel_name="python3")
client.execute()
nbformat.write(nb, path)
print("notebook written")
