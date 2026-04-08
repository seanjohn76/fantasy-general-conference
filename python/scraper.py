import random
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin

import nltk
import pandas as pd
import requests
from bs4 import BeautifulSoup
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer


BASE_URL = "https://www.churchofjesuschrist.org"
ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "00_data"


def ensure_nltk_resources() -> None:
    """Download required NLTK data if missing."""
    resources = [
        ("corpora/stopwords", "stopwords"),
        ("corpora/wordnet", "wordnet"),
        ("corpora/omw-1.4", "omw-1.4"),
    ]
    for lookup_key, download_name in resources:
        try:
            nltk.data.find(lookup_key)
        except LookupError:
            nltk.download(download_name, quiet=True)


def conference_urls(years: range, months: list[str]) -> list[str]:
    return [
        f"{BASE_URL}/study/general-conference/{year}/{month}"
        for year in years
        for month in months
    ]


def get_soup(url: str) -> BeautifulSoup:
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def extract_talk_links(conference_url: str) -> list[str]:
    soup = get_soup(conference_url)
    links = []
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "")
        if href.startswith("/study/general-conference/") and "session" not in href:
            links.append(urljoin(BASE_URL, href))
    return sorted(set(links))


def extract_talk_text(talk_url: str) -> str:
    soup = get_soup(talk_url)
    blocks = [node.get_text(" ", strip=True) for node in soup.select("div.body-block")]
    full_text = " ".join(blocks)
    full_text = re.sub(r"\n+", " ", full_text)
    full_text = re.sub(r"\s+", " ", full_text).strip()
    return full_text


def scrape_talks(years: range, months: list[str]) -> pd.DataFrame:
    all_rows: list[dict[str, str]] = []
    for conf_url in conference_urls(years, months):
        talk_links = extract_talk_links(conf_url)
        for talk_link in talk_links:
            all_rows.append(
                {
                    "title": talk_link.rstrip("/").split("/")[-1],
                    "full_text": extract_talk_text(talk_link),
                }
            )
    talks_df = pd.DataFrame(all_rows)
    if talks_df.empty:
        return talks_df
    talks_df = talks_df[talks_df["full_text"] != ""].copy()
    talks_df.reset_index(drop=True, inplace=True)
    return talks_df


def tokenize_words(talks_df: pd.DataFrame) -> list[str]:
    ensure_nltk_resources()
    stop_words = set(stopwords.words("english"))
    combined_text = " ".join(talks_df["full_text"].tolist())
    cleaned_text = re.sub(r"[^\w\s]", " ", combined_text)
    cleaned_text = re.sub(r"[^a-zA-Z]", " ", cleaned_text).lower()
    words = re.split(r"\s+", cleaned_text.strip())
    return [w for w in words if w and w not in stop_words]


def build_word_counts(words: list[str]) -> pd.DataFrame:
    word_groups = pd.read_csv(DATA_DIR / "word groups.csv")
    lemmatizer = WordNetLemmatizer()

    counts = Counter(words)
    word_counts = pd.DataFrame({"word": list(counts.keys()), "count": list(counts.values())})
    word_counts["word"] = word_counts["word"].astype(str)
    word_counts["stem_word"] = word_counts["word"].map(lemmatizer.lemmatize)
    word_counts = word_counts.merge(word_groups, how="left", on="stem_word")
    word_counts["grouped_word"] = word_counts["grouped_word"].fillna(word_counts["stem_word"])

    word_counts["stem_word_count"] = word_counts.groupby("stem_word")["count"].transform("sum")
    word_counts["grouped_word_count"] = word_counts.groupby("grouped_word")["count"].transform("sum")
    word_counts = word_counts[word_counts["grouped_word"].str.len() > 2].copy()
    return word_counts


def build_grouped_word_counts(word_counts: pd.DataFrame, talks_count: int) -> pd.DataFrame:
    grouped = (
        word_counts[["grouped_word", "grouped_word_count"]]
        .drop_duplicates()
        .sort_values("grouped_word_count", ascending=False)
        .copy()
    )
    grouped["count_per_talk"] = grouped["grouped_word_count"] / talks_count

    def size_label(value: float) -> str:
        if value >= 4:
            return "4 per talk"
        if value >= 3:
            return "3 per talk"
        if value >= 1.9:
            return "1.9 per talk"
        if value >= 1.2:
            return "1.2 per talk"
        if value >= 0.75:
            return "0.75 per talk"
        if value >= 0.5:
            return "0.5 per talk"
        if value >= 0.3:
            return "0.3 per talk"
        if value >= 0.15:
            return "0.15 per talk"
        return "remove"

    def points(value: float) -> int:
        if value >= 4:
            return 10
        if value >= 3:
            return 15
        if value >= 1.9:
            return 20
        if value >= 1.2:
            return 35
        if value >= 0.75:
            return 55
        if value >= 0.5:
            return 80
        if value >= 0.3:
            return 150
        if value >= 0.15:
            return 250
        return 0

    grouped["group_size"] = grouped["count_per_talk"].map(size_label)
    grouped["points_group"] = grouped["count_per_talk"].map(points)
    grouped = grouped[grouped["group_size"] != "remove"].copy()
    return grouped


def build_word_variants(word_counts: pd.DataFrame, max_len: int = 50) -> pd.DataFrame:
    wc = word_counts.copy()
    wc["word"] = wc["word"].fillna(wc["stem_word"])
    wc = wc.sort_values(["grouped_word", "grouped_word_count", "count"], ascending=[True, False, False])

    variants = (
        wc.groupby("grouped_word")["word"]
        .apply(lambda s: "|".join(s.astype(str).tolist()))
        .reset_index(name="variants")
    )

    def trim_variant(text: str) -> str:
        if len(text) <= max_len:
            return text
        short = text[:max_len]
        return re.sub(r"\|[^|]*$", "", short)

    variants["variants"] = variants["variants"].map(trim_variant)
    return variants


def build_candidate_words(
    grouped_word_counts: pd.DataFrame, word_variants: pd.DataFrame
) -> pd.DataFrame:
    candidates_list = pd.read_csv(DATA_DIR / "candidates list.csv")
    theme_groups = pd.read_csv(DATA_DIR / "theme groups.csv")

    candidate_words = grouped_word_counts.merge(
        candidates_list[candidates_list["candidate"] == 1], how="inner", on="grouped_word"
    )
    candidate_words = candidate_words.merge(word_variants, how="left", on="grouped_word")
    candidate_words = candidate_words.merge(theme_groups, how="left", on="grouped_word")

    wildcards = ["wildcard1", "wildcard2", "wildcard3", "wildcard4", "wildcard5"]
    missing_mask = candidate_words["theme_group"].isna()
    candidate_words.loc[missing_mask, "theme_group"] = [
        random.choice(wildcards) for _ in range(missing_mask.sum())
    ]
    return candidate_words


def run_pipeline(year_start: int = 2023, year_end: int = 2025, months: list[str] | None = None) -> None:
    months = months or ["10", "04"]
    talks_df = scrape_talks(range(year_start, year_end + 1), months)
    if talks_df.empty:
        raise RuntimeError("No talks were scraped. Check network access or URL structure.")

    words = tokenize_words(talks_df)
    word_counts = build_word_counts(words)
    grouped_word_counts = build_grouped_word_counts(word_counts, talks_count=len(talks_df))
    candidate_variants = build_word_variants(word_counts, max_len=50)
    candidate_words = build_candidate_words(grouped_word_counts, candidate_variants)

    talks_df.to_csv(DATA_DIR / "generated_talks.csv", index=False)
    word_counts.to_csv(DATA_DIR / "generated_word_counts.csv", index=False)
    grouped_word_counts.to_csv(DATA_DIR / "generated_grouped_word_counts.csv", index=False)
    candidate_variants.to_csv(DATA_DIR / "generated_word_variants.csv", index=False)
    candidate_words.to_csv(DATA_DIR / "generated_candidate_words.csv", index=False)

    print("Pipeline complete.")
    print(f"Talks scraped: {len(talks_df)}")
    print(f"Candidate words: {len(candidate_words)}")


if __name__ == "__main__":
    run_pipeline()
