from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "00_data"


def run_new_candidate_check() -> None:
    grouped_word_counts = pd.read_csv(DATA_DIR / "generated_grouped_word_counts.csv")
    candidates_list = pd.read_csv(DATA_DIR / "candidates list.csv")

    tst = grouped_word_counts.merge(
        candidates_list[candidates_list["candidate"] == 1][["grouped_word"]],
        on="grouped_word",
        how="left",
        indicator=True,
    )
    tst = tst[tst["_merge"] == "left_only"].drop(columns="_merge")

    output_path = DATA_DIR / "test.csv"
    tst.to_csv(output_path, index=False)
    print(f"Wrote non-candidate words to: {output_path}")


if __name__ == "__main__":
    run_new_candidate_check()
