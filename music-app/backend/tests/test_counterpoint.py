from music21 import interval
from music21 import stream

from app.harmonizer.chords import choose_chord_progression
from app.harmonizer.counterpoint import generate_counter_melody_part
from app.harmonizer.key_analysis import analyze_key


def _build_counter_melody(melody_part):
    key_obj = analyze_key(melody_part)
    measures = list(melody_part.getElementsByClass(stream.Measure))
    progression = choose_chord_progression(measures, key_obj)
    counter_part = generate_counter_melody_part(measures, progression, key_obj)
    melody_notes = [n for m in measures for n in m.notes]
    counter_notes = [n for m in counter_part.getElementsByClass(stream.Measure) for n in m.notes]
    return melody_notes, counter_notes


def test_counter_melody_has_one_note_per_melody_note(c_major_melody_part):
    melody_notes, counter_notes = _build_counter_melody(c_major_melody_part)
    assert len(melody_notes) == len(counter_notes)


def test_counter_melody_stays_below_the_melody(c_major_melody_part):
    melody_notes, counter_notes = _build_counter_melody(c_major_melody_part)
    for mel, cp in zip(melody_notes, counter_notes):
        assert cp.pitch.ps < mel.pitch.ps


def test_no_parallel_perfect_intervals(c_major_melody_part):
    melody_notes, counter_notes = _build_counter_melody(c_major_melody_part)
    prev = None
    for mel, cp in zip(melody_notes, counter_notes):
        if prev is not None:
            prev_mel, prev_cp = prev
            prev_iv = interval.Interval(prev_cp.pitch, prev_mel.pitch)
            cur_iv = interval.Interval(cp.pitch, mel.pitch)
            if prev_iv.simpleName in ("P5", "P8", "P1") and cur_iv.simpleName == prev_iv.simpleName:
                mel_dir = mel.pitch.ps - prev_mel.pitch.ps
                cp_dir = cp.pitch.ps - prev_cp.pitch.ps
                is_parallel = mel_dir != 0 and (mel_dir > 0) == (cp_dir > 0)
                assert not is_parallel, f"parallel {cur_iv.simpleName} at {mel.nameWithOctave}"
        prev = (mel, cp)


def test_most_intervals_are_consonant(c_major_melody_part):
    melody_notes, counter_notes = _build_counter_melody(c_major_melody_part)
    consonant_pc = {0, 3, 4, 7, 8, 9}
    consonant_count = 0
    for mel, cp in zip(melody_notes, counter_notes):
        pc_interval = (mel.pitch.ps - cp.pitch.ps) % 12
        if pc_interval in consonant_pc:
            consonant_count += 1
    assert consonant_count / len(melody_notes) >= 0.8
