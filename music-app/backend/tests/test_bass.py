from music21 import stream

from app.harmonizer.bass import generate_bass_part
from app.harmonizer.chords import choose_chord_progression
from app.harmonizer.key_analysis import analyze_key


def test_bass_has_one_measure_per_melody_measure(c_major_melody_part):
    key_obj = analyze_key(c_major_melody_part)
    measures = list(c_major_melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    bass_part = generate_bass_part(measures, progression)
    bass_measures = list(bass_part.getElementsByClass(stream.Measure))
    assert len(bass_measures) == len(measures)


def test_bass_first_note_matches_chord_root(c_major_melody_part):
    key_obj = analyze_key(c_major_melody_part)
    measures = list(c_major_melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    bass_part = generate_bass_part(measures, progression)
    bass_measures = list(bass_part.getElementsByClass(stream.Measure))
    for bass_measure, mc in zip(bass_measures, progression):
        first_note = bass_measure.notes[0]
        assert first_note.pitch.pitchClass == mc.chord.root().pitchClass


def test_bass_notes_stay_in_low_register(c_major_melody_part):
    key_obj = analyze_key(c_major_melody_part)
    measures = list(c_major_melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    bass_part = generate_bass_part(measures, progression)
    for n in bass_part.flatten().notes:
        assert n.pitch.octave <= 3


def test_bass_measure_durations_match_melody(c_major_melody_part):
    key_obj = analyze_key(c_major_melody_part)
    measures = list(c_major_melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    bass_part = generate_bass_part(measures, progression)
    bass_measures = list(bass_part.getElementsByClass(stream.Measure))
    for melody_measure, bass_measure in zip(measures, bass_measures):
        expected = melody_measure.barDuration.quarterLength
        actual = sum(n.quarterLength for n in bass_measure.notes)
        assert actual == expected
