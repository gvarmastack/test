import pandas as pd
import json
import re

# ===== CONFIG =====
EXCEL_PATH = "Universal_Compliance_Activities_CompanyActLaw.xlsx"
SHEET_NAME = 0
OUTPUT_JSON = "output.json"

# Columns that must become arrays
ARRAY_COLUMNS = {
    "Specific Actions Required",
    "Dependencies"
}
# ==================

def split_to_list(value):
    """
    Converts multiline / bullet text into clean list
    """
    if not isinstance(value, str):
        return value

    # Split on newline
    parts = value.split("\n")

    clean = []
    for p in parts:
        # Remove numbering or bullet symbols
        p = re.sub(r"^[\d]+[\.\)]\s*", "", p)   # 1. 2)
        p = re.sub(r"^[•\-]\s*", "", p)         # • -
        p = p.strip()
        if p:
            clean.append(p)

    return clean if clean else value


def excel_to_json(excel_path, sheet_name, output_path):
    df = pd.read_excel(excel_path, sheet_name=sheet_name)

    # Replace NaN with None
    df = df.where(pd.notnull(df), None)

    records = []

    for _, row in df.iterrows():
        item = {}
        for col, val in row.items():
            if col in ARRAY_COLUMNS and val is not None:
                item[col] = split_to_list(val)
            else:
                item[col] = val
        records.append(item)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    print(f"JSON successfully created: {output_path}")


if __name__ == "__main__":
    excel_to_json(EXCEL_PATH, SHEET_NAME, OUTPUT_JSON)
