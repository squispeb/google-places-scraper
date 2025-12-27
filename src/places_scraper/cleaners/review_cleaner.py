"""Review data cleaning and deduplication."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd


class ReviewCleaner:
    """Clean and deduplicate review data from CSV files."""

    def __init__(
        self,
        reviews_csv_path: str | Path,
        places_csv_path: str | Path | None = None,
    ):
        """
        Initialize the review cleaner.

        Args:
            reviews_csv_path: Path to the reviews CSV file
            places_csv_path: Optional path to cleaned places CSV (for orphan detection)
        """
        self.reviews_path = Path(reviews_csv_path)
        self.df = pd.read_csv(self.reviews_path)
        self.original_count = len(self.df)

        self.valid_place_ids: set[str] | None = None
        if places_csv_path:
            places_df = pd.read_csv(places_csv_path)
            self.valid_place_ids = set(places_df["place_id"].unique())

    def create_backup(self) -> Path:
        """Create a backup of the original file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.reviews_path.with_suffix(f".backup_{timestamp}.csv")
        shutil.copy2(self.reviews_path, backup_path)
        return backup_path

    def find_duplicates(self) -> pd.DataFrame:
        """
        Find duplicate reviews.

        Reviews are considered duplicates if they have the same:
        - place_id
        - author_name
        - text (or both empty)
        """
        duplicate_cols = ["place_id", "author_name"]
        if "text" in self.df.columns:
            duplicate_cols.append("text")

        return self.df[self.df.duplicated(subset=duplicate_cols, keep=False)]

    def find_orphaned_reviews(self) -> pd.DataFrame:
        """
        Find reviews for places not in the valid places set.

        Returns:
            DataFrame of orphaned reviews
        """
        if self.valid_place_ids is None:
            return pd.DataFrame()

        return self.df[~self.df["place_id"].isin(self.valid_place_ids)]

    def get_stats(self) -> dict:
        """Get statistics about the reviews."""
        stats = {
            "total_reviews": self.original_count,
            "unique_places": self.df["place_id"].nunique(),
            "duplicate_reviews": len(self.find_duplicates()) // 2,  # Pairs
        }

        if self.valid_place_ids is not None:
            orphaned = self.find_orphaned_reviews()
            stats["orphaned_reviews"] = len(orphaned)
            stats["orphaned_places"] = (
                orphaned["place_id"].nunique() if len(orphaned) > 0 else 0
            )

        return stats

    def remove_duplicates(
        self,
        remove_orphans: bool = True,
        backup: bool = True,
    ) -> pd.DataFrame:
        """
        Remove duplicate and optionally orphaned reviews.

        Args:
            remove_orphans: Whether to remove reviews for places not in valid set
            backup: Whether to create a backup

        Returns:
            Cleaned DataFrame
        """
        if backup:
            backup_path = self.create_backup()
            print(f"Backup created: {backup_path}")

        # Remove duplicates
        duplicate_cols = ["place_id", "author_name"]
        if "text" in self.df.columns:
            duplicate_cols.append("text")

        cleaned_df = self.df.drop_duplicates(subset=duplicate_cols, keep="first")
        duplicates_removed = self.original_count - len(cleaned_df)

        # Remove orphans if requested and we have valid place IDs
        orphans_removed = 0
        if remove_orphans and self.valid_place_ids is not None:
            before_orphan_removal = len(cleaned_df)
            cleaned_df = cleaned_df[cleaned_df["place_id"].isin(self.valid_place_ids)]
            orphans_removed = before_orphan_removal - len(cleaned_df)

        print(f"\nReview Cleaning Summary:")
        print(f"  Original reviews: {self.original_count:,}")
        print(f"  Duplicates removed: {duplicates_removed:,}")
        print(f"  Orphans removed: {orphans_removed:,}")
        print(f"  Final review count: {len(cleaned_df):,}")

        return cleaned_df

    def save_cleaned_reviews(
        self,
        output_path: str | Path | None = None,
        remove_orphans: bool = True,
        backup: bool = True,
        overwrite_original: bool = False,
    ) -> Path:
        """
        Clean and save reviews to a file.

        Args:
            output_path: Path for the output file
            remove_orphans: Whether to remove orphaned reviews
            backup: Whether to create a backup
            overwrite_original: Whether to overwrite the original file

        Returns:
            Path to the saved file
        """
        cleaned_df = self.remove_duplicates(
            remove_orphans=remove_orphans,
            backup=backup,
        )

        if overwrite_original and not output_path:
            output_file = self.reviews_path
        elif output_path:
            output_file = Path(output_path)
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = (
                self.reviews_path.parent
                / f"{self.reviews_path.stem}_cleaned_{timestamp}.csv"
            )

        cleaned_df.to_csv(output_file, index=False)
        print(f"\nCleaned reviews saved to: {output_file}")

        return output_file

    def print_analysis(self):
        """Print analysis of the reviews data."""
        stats = self.get_stats()

        print(f"\n{'=' * 80}")
        print("REVIEW ANALYSIS")
        print(f"{'=' * 80}\n")

        print(f"Total reviews: {stats['total_reviews']:,}")
        print(f"Unique places: {stats['unique_places']:,}")
        print(f"Duplicate reviews: {stats['duplicate_reviews']:,}")

        if "orphaned_reviews" in stats:
            print(f"Orphaned reviews: {stats['orphaned_reviews']:,}")
            print(f"Orphaned places: {stats['orphaned_places']:,}")

        # Rating distribution
        if "rating" in self.df.columns:
            print(f"\nRating distribution:")
            for rating in sorted(self.df["rating"].unique()):
                count = len(self.df[self.df["rating"] == rating])
                pct = count / len(self.df) * 100
                print(f"  {rating} stars: {count:,} ({pct:.1f}%)")

    def preview_cleaning(self, sample_size: int = 3):
        """Preview duplicate reviews without making changes."""
        print(f"\n{'=' * 80}")
        print("PREVIEW: Review Duplicates")
        print(f"{'=' * 80}\n")

        duplicates = self.find_duplicates()

        if len(duplicates) == 0:
            print("No duplicate reviews found!")
            return

        # Group by place_id and author
        groups = duplicates.groupby(["place_id", "author_name"])
        shown = 0

        for (place_id, author), group in groups:
            if shown >= sample_size:
                break

            print(f"\nPlace ID: {place_id}")
            print(f"Author: {author}")
            print(f"Duplicate count: {len(group)}")

            for i, (_, row) in enumerate(group.iterrows()):
                text_preview = str(row.get("text", ""))[:50]
                if len(str(row.get("text", ""))) > 50:
                    text_preview += "..."
                print(
                    f"  [{i + 1}] Rating: {row.get('rating', 'N/A')} - {text_preview}"
                )

            print("-" * 80)
            shown += 1


def deduplicate_reviews(
    reviews_data: list[dict],
    valid_place_ids: set[str] | None = None,
) -> list[dict]:
    """
    Deduplicate a list of review dictionaries.

    Args:
        reviews_data: List of review dictionaries
        valid_place_ids: Optional set of valid place IDs (removes orphans)

    Returns:
        Deduplicated list of reviews
    """
    if not reviews_data:
        return []

    df = pd.DataFrame(reviews_data)

    # Determine duplicate columns
    duplicate_cols = ["place_id"]
    if "author_name" in df.columns:
        duplicate_cols.append("author_name")
    if "text" in df.columns:
        duplicate_cols.append("text")

    cleaned_df = df.drop_duplicates(subset=duplicate_cols, keep="first")

    # Remove orphans if valid_place_ids provided
    if valid_place_ids is not None and "place_id" in cleaned_df.columns:
        cleaned_df = cleaned_df[cleaned_df["place_id"].isin(valid_place_ids)]

    return cleaned_df.to_dict("records")
