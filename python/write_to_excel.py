from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.table import Table, TableStyleInfo


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "00_data"
WORKBOOK_PATH = ROOT_DIR / "Fantasy General Conference.xlsx"


def add_table(ws, df: pd.DataFrame, table_name: str, start_row: int) -> int:
    if df.empty:
        return start_row + 2

    headers = df.columns.tolist()
    for col_idx, header in enumerate(headers, start=1):
        ws.cell(row=start_row, column=col_idx, value=header)

    for row_offset, row in enumerate(df.itertuples(index=False), start=1):
        for col_idx, value in enumerate(row, start=1):
            ws.cell(row=start_row + row_offset, column=col_idx, value=value)

    end_row = start_row + len(df)
    end_col = len(headers)
    ref = f"A{start_row}:{chr(64 + end_col)}{end_row}"
    table = Table(displayName=table_name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(table)
    return end_row + 2


def build_excel_data() -> None:
    candidate_words = pd.read_csv(DATA_DIR / "generated_candidate_words.csv")

    random_groups = (
        candidate_words[["theme_group"]]
        .drop_duplicates()
        .loc[lambda d: ~d["theme_group"].str.contains("wildcard", na=False)]
        .sample(n=3, replace=False)
        .reset_index(drop=True)
    )

    random_wildcards = (
        candidate_words[["theme_group"]]
        .drop_duplicates()
        .loc[lambda d: d["theme_group"].str.contains("wildcard", na=False)]
        .sample(n=3, replace=False)
        .reset_index(drop=True)
    )

    chosen_groups = pd.concat([random_groups, random_wildcards])["theme_group"].tolist()
    selected = candidate_words[candidate_words["theme_group"].isin(chosen_groups)].copy()
    sampled_frames = []
    for theme_group, theme_df in selected.groupby("theme_group"):
        sampled = theme_df.sample(n=min(8, len(theme_df)), replace=False).copy()
        sampled["theme_group"] = theme_group
        sampled_frames.append(sampled)
    if not sampled_frames:
        raise RuntimeError("No random words could be selected from chosen theme groups.")
    random_words = pd.concat(sampled_frames, ignore_index=True).sort_values(
        ["theme_group", "points_group"]
    )
    random_words["lookup"] = (
        random_words.groupby("theme_group").cumcount().add(1).astype(str)
    )
    random_words["lookup"] = random_words["theme_group"] + random_words["lookup"]

    try:
        wb = load_workbook(WORKBOOK_PATH)
    except Exception as exc:
        # Fallback for malformed workbook parts (e.g., broken drawing references).
        print(f"Warning: could not open existing workbook, creating new one ({exc}).")
        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]
    if "Data" in wb.sheetnames:
        del wb["Data"]
    ws = wb.create_sheet("Data")

    row = 1
    row = add_table(ws, random_words, "RandomWords", row)
    row = add_table(ws, random_groups, "RandomGroups", row)
    add_table(ws, random_wildcards, "RandomWildcards", row)

    wb.save(WORKBOOK_PATH)
    print(f"Updated workbook: {WORKBOOK_PATH}")


if __name__ == "__main__":
    build_excel_data()
