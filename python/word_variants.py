import re
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "00_data"


def trim_variant(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    short = text[:max_len]
    return re.sub(r"\|[^|]*$", "", short)


def build_word_variants(max_len: int = 35) -> pd.DataFrame:
    word_counts = pd.read_csv(DATA_DIR / "generated_word_counts.csv")
    word_counts = word_counts.sort_values(
        ["grouped_word", "grouped_word_count", "count"], ascending=[True, False, False]
    )

    variants = (
        word_counts.groupby("grouped_word")["word"]
        .apply(lambda s: "|".join(s.fillna("").astype(str).tolist()))
        .reset_index(name="variants")
    )
    variants["variants"] = variants["variants"].map(lambda t: trim_variant(t, max_len))
    return variants


def main() -> None:
    variants = build_word_variants(max_len=35)
    output_path = DATA_DIR / "generated_word_variants_35.csv"
    variants.to_csv(output_path, index=False)
    print(f"Wrote word variants to: {output_path}")


if __name__ == "__main__":
    main()
