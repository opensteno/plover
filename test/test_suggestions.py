"""Unit tests for suggestions.py."""

import pytest

from plover.steno_dictionary import StenoDictionary, StenoDictionaryCollection
from plover.suggestions import Suggestion, Suggestions


def find(entries, translation):
    d = StenoDictionary()
    d.update(entries)
    return Suggestions(StenoDictionaryCollection([d])).find(translation)


@pytest.mark.parametrize(
    "text",
    [
        '{~|"}',
        '{^~|"}',
        '{~|"^}',
        '{^~|"^}',
    ],
)
def test_find_carry_capitalization(text):
    assert find({("KW-GS",): text}, '"') == [Suggestion(text, [("KW-GS",)])]


def test_find_all_quotes():
    # Quotes from the default dictionary.
    entries = {
        ("KR*GS",): '{^"}',
        ("KR-GS",): '{^~|"}',
        ("KW-GS",): '{~|"^}',
    }
    assert sorted(find(entries, '"')) == sorted(
        Suggestion(text, [strokes]) for strokes, text in entries.items()
    )
