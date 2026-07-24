from music21 import key as m21key
from music21 import stream

from app.harmonizer.chords import choose_chord_progression
from app.harmonizer.key_analysis import analyze_key, diatonic_numerals


def test_progression_covers_every_measure(c_major_melody_part):
    key_obj = analyze_key(c_major_melody_part)
    measures = list(c_major_melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    assert len(progression) == len(measures)


def test_all_chosen_chords_are_diatonic(c_major_melody_part):
    key_obj = analyze_key(c_major_melody_part)
    measures = list(c_major_melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    valid = set(diatonic_numerals(key_obj))
    assert all(mc.numeral in valid for mc in progression)


def test_final_measure_resolves_to_tonic(c_major_melody_part):
    key_obj = analyze_key(c_major_melody_part)
    measures = list(c_major_melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    tonic_numeral = "I" if key_obj.mode == "major" else "i"
    assert progression[-1].numeral == tonic_numeral


def test_empty_measures_returns_empty_progression():
    assert choose_chord_progression([], m21key.Key("C")) == []
