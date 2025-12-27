"""Place data cleaning and deduplication."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd


CleaningStrategy = Literal[
    "keep-first",
    "keep-last",
    "keep-highest-rating",
    "keep-most-complete",
]


class PlaceCleaner:
    """Clean and deduplicate places data from CSV files."""

    STRATEGIES: list[CleaningStrategy] = [
        "keep-first",
        "keep-last",
        "keep-highest-rating",
        "keep-most-complete",
    ]

    def __init__(self, csv_path: str | Path):
        """
        Initialize the cleaner with a CSV file.

        Args:
            csv_path: Path to the CSV file containing places data
        """
        self.csv_path = Path(csv_path)
        self.df = pd.read_csv(self.csv_path)
        self.original_count = len(self.df)

    def create_backup(self) -> Path:
        """
        Create a backup of the original file.

        Returns:
            Path to the backup file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.csv_path.with_suffix(f".backup_{timestamp}.csv")
        shutil.copy2(self.csv_path, backup_path)
        return backup_path

    def _count_non_null_fields(self, row: pd.Series) -> int:
        """Count non-null fields in a row."""
        return row.notna().sum()

    def find_duplicates(self) -> pd.DataFrame:
        """
        Find duplicate places by place_id.

        Returns:
            DataFrame containing only duplicate rows
        """
        return self.df[self.df.duplicated(subset=["place_id"], keep=False)]

    def get_duplicate_count(self) -> int:
        """Get the number of duplicate place_ids."""
        return self.df.duplicated(subset=["place_id"]).sum()

    def remove_duplicates(
        self,
        strategy: CleaningStrategy = "keep-first",
        backup: bool = True,
    ) -> pd.DataFrame:
        """
        Remove duplicate places using the specified strategy.

        Args:
            strategy: Strategy for keeping records
            backup: Whether to create a backup before cleaning

        Returns:
            Cleaned DataFrame
        """
        if strategy not in self.STRATEGIES:
            raise ValueError(
                f"Invalid strategy. Choose from: {', '.join(self.STRATEGIES)}"
            )

        if backup:
            backup_path = self.create_backup()
            print(f"Backup created: {backup_path}")

        if strategy == "keep-first":
            cleaned_df = self.df.drop_duplicates(subset=["place_id"], keep="first")

        elif strategy == "keep-last":
            cleaned_df = self.df.drop_duplicates(subset=["place_id"], keep="last")

        elif strategy == "keep-highest-rating":
            cleaned_df = self.df.sort_values(
                "rating", ascending=False, na_position="last"
            )
            cleaned_df = cleaned_df.drop_duplicates(subset=["place_id"], keep="first")

        elif strategy == "keep-most-complete":
            self.df["_completeness_score"] = self.df.apply(
                self._count_non_null_fields, axis=1
            )
            cleaned_df = self.df.sort_values("_completeness_score", ascending=False)
            cleaned_df = cleaned_df.drop_duplicates(subset=["place_id"], keep="first")
            cleaned_df = cleaned_df.drop(columns=["_completeness_score"])

        records_removed = self.original_count - len(cleaned_df)

        print(f"\nCleaning Summary:")
        print(f"  Strategy: {strategy}")
        print(f"  Original records: {self.original_count:,}")
        print(f"  Records after cleaning: {len(cleaned_df):,}")
        print(f"  Records removed: {records_removed:,}")

        return cleaned_df

    def save_cleaned_data(
        self,
        output_path: str | Path | None = None,
        strategy: CleaningStrategy = "keep-first",
        backup: bool = True,
        overwrite_original: bool = False,
    ) -> Path:
        """
        Clean the data and save to a file.

        Args:
            output_path: Path for the output file (default: auto-generated)
            strategy: Cleaning strategy to use
            backup: Whether to create a backup
            overwrite_original: Whether to overwrite the original file

        Returns:
            Path to the saved file
        """
        cleaned_df = self.remove_duplicates(strategy=strategy, backup=backup)

        if overwrite_original and not output_path:
            output_file = self.csv_path
        elif output_path:
            output_file = Path(output_path)
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = (
                self.csv_path.parent / f"{self.csv_path.stem}_cleaned_{timestamp}.csv"
            )

        cleaned_df.to_csv(output_file, index=False)
        print(f"\nCleaned data saved to: {output_file}")

        return output_file

    def preview_cleaning(
        self,
        strategy: CleaningStrategy = "keep-first",
        sample_size: int = 5,
    ):
        """
        Preview what would be cleaned without making changes.

        Args:
            strategy: Cleaning strategy to preview
            sample_size: Number of duplicate examples to show
        """
        print(f"\n{'=' * 80}")
        print(f"PREVIEW: Cleaning with strategy '{strategy}'")
        print(f"{'=' * 80}\n")

        duplicates = self.find_duplicates()

        if len(duplicates) == 0:
            print("No duplicates found!")
            return

        duplicate_place_ids = duplicates["place_id"].unique()[:sample_size]

        for place_id in duplicate_place_ids:
            group = self.df[self.df["place_id"] == place_id]

            print(f"\nPlace: {group['name'].iloc[0]}")
            print(f"Place ID: {place_id}")
            print(f"Total occurrences: {len(group)}")

            if strategy == "keep-first":
                kept = group.iloc[0]
                print(f"-> Will keep: First occurrence (row {group.index[0]})")

            elif strategy == "keep-last":
                kept = group.iloc[-1]
                print(f"-> Will keep: Last occurrence (row {group.index[-1]})")

            elif strategy == "keep-highest-rating":
                sorted_group = group.sort_values(
                    "rating", ascending=False, na_position="last"
                )
                kept = sorted_group.iloc[0]
                print(f"-> Will keep: Highest rating ({kept['rating']})")

            elif strategy == "keep-most-complete":
                group_with_scores = group.copy()
                group_with_scores["_score"] = group_with_scores.apply(
                    self._count_non_null_fields, axis=1
                )
                sorted_group = group_with_scores.sort_values("_score", ascending=False)
                kept = sorted_group.iloc[0]
                print(
                    f"-> Will keep: Most complete record ({int(kept['_score'])} fields filled)"
                )

            if "search_location" in kept:
                print(f"   Location: {kept['search_location']}")
            if "place_type_searched" in kept:
                print(f"   Type: {kept['place_type_searched']}")
            print("-" * 80)

    def analyze(self, top_n: int = 10):
        """
        Analyze duplicates in the data.

        Args:
            top_n: Number of top duplicates to show
        """
        print(f"\n{'=' * 80}")
        print("DUPLICATE ANALYSIS")
        print(f"{'=' * 80}\n")

        print(f"Total records: {self.original_count:,}")
        print(f"Unique place_ids: {self.df['place_id'].nunique():,}")
        print(f"Duplicate records: {self.get_duplicate_count():,}")

        # Count occurrences per place_id
        counts = self.df["place_id"].value_counts()
        duplicated_counts = counts[counts > 1]

        if len(duplicated_counts) == 0:
            print("\nNo duplicates found!")
            return

        print(f"\nPlaces with duplicates: {len(duplicated_counts):,}")
        print(f"\nTop {top_n} most duplicated places:")

        for place_id, count in duplicated_counts.head(top_n).items():
            name = self.df[self.df["place_id"] == place_id]["name"].iloc[0]
            print(f"  - {name}: {count} occurrences")


def deduplicate_places(
    places_data: list[dict],
    strategy: CleaningStrategy = "keep-first",
) -> list[dict]:
    """
    Deduplicate a list of place dictionaries.

    Args:
        places_data: List of place dictionaries
        strategy: Deduplication strategy

    Returns:
        Deduplicated list of places
    """
    if not places_data:
        return []

    df = pd.DataFrame(places_data)

    if "place_id" not in df.columns:
        return places_data

    if strategy == "keep-first":
        cleaned_df = df.drop_duplicates(subset=["place_id"], keep="first")
    elif strategy == "keep-last":
        cleaned_df = df.drop_duplicates(subset=["place_id"], keep="last")
    elif strategy == "keep-highest-rating":
        if "rating" in df.columns:
            cleaned_df = df.sort_values("rating", ascending=False, na_position="last")
            cleaned_df = cleaned_df.drop_duplicates(subset=["place_id"], keep="first")
        else:
            cleaned_df = df.drop_duplicates(subset=["place_id"], keep="first")
    elif strategy == "keep-most-complete":
        df["_score"] = df.notna().sum(axis=1)
        cleaned_df = df.sort_values("_score", ascending=False)
        cleaned_df = cleaned_df.drop_duplicates(subset=["place_id"], keep="first")
        cleaned_df = cleaned_df.drop(columns=["_score"])
    else:
        cleaned_df = df.drop_duplicates(subset=["place_id"], keep="first")

    return cleaned_df.to_dict("records")
