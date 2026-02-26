from pathlib import Path
from typing import Dict, List, TypedDict

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "dataset_processed.csv"


class WordData(TypedDict, total=False):
    hebrew: str
    ipa: str


class ChapterData:
    def __init__(self) -> None:
        self.df = pd.read_csv(DATA_PATH)
        grouped = self.df.groupby("Chapter")
        self.words_by_chapter: Dict[int, List[WordData]] = {}
        for chapter, group in grouped:
            chapter_words: List[WordData] = []
            for _, row in group.iterrows():
                word: WordData = {
                    "hebrew": row["Hebrew"],
                    "ipa": row["IPA"],
                }
                chapter_words.append(word)
            self.words_by_chapter[int(chapter)] = chapter_words

    def available_chapters(self) -> List[int]:
        return sorted(self.words_by_chapter.keys())

    def word_count_for(self, chapter: int) -> int:
        return len(self.words_for(chapter))

    def _ensure_chapter(self, chapter: int) -> None:
        if chapter not in self.words_by_chapter:
            raise ValueError(f"Chapter {chapter} not found")

    def words_for(self, chapter: int) -> List[WordData]:
        """Get all word data for a chapter"""
        self._ensure_chapter(chapter)
        return self.words_by_chapter[chapter]


chapter_data = ChapterData()
