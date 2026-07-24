"""Key detection and diatonic chord vocabulary for a given key."""
from __future__ import annotations

from music21 import key as m21key
from music21 import roman
from music21 import stream

MAJOR_NUMERALS = ["I", "ii", "iii", "IV", "V", "vi", "viio"]
MINOR_NUMERALS = ["i", "iio", "III", "iv", "V", "VI", "viio"]


def analyze_key(part: stream.Stream) -> m21key.Key:
    """Detect the most likely key of a melodic line."""
    return part.analyze("key")


def diatonic_numerals(key_obj: m21key.Key) -> list[str]:
    return MAJOR_NUMERALS if key_obj.mode == "major" else MINOR_NUMERALS


def build_diatonic_chords(key_obj: m21key.Key) -> dict[str, roman.RomanNumeral]:
    """Return the seven diatonic triads for ``key_obj``, keyed by roman numeral."""
    chords: dict[str, roman.RomanNumeral] = {}
    for numeral in diatonic_numerals(key_obj):
        chords[numeral] = roman.RomanNumeral(numeral, key_obj)
    return chords
