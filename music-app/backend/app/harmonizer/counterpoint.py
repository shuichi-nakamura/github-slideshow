"""Rule-based counter-melody generation (simplified first-species style).

For every melody note we pick one note for a second voice, scoring
candidates drawn from the current measure's chord tones and the
diatonic scale by:

* consonance with the melody note,
* avoidance of parallel/direct perfect fifths and octaves,
* preference for contrary/oblique motion,
* smooth (mostly stepwise) motion within the counter-melody itself,
* staying in a register below the melody.

This is a heuristic greedy search, not a full species-counterpoint
solver, but it keeps the generated line singable and mostly rule
compliant.
"""
from __future__ import annotations

from music21 import clef
from music21 import instrument
from music21 import interval as m21interval
from music21 import key as m21key
from music21 import meter
from music21 import note
from music21 import pitch
from music21 import stream

from .chords import MeasureChord

CONSONANT_PC = {0, 3, 4, 7, 8, 9}  # unison/8ve, m3, M3, P5, m6, M6
MILD_DISSONANT_PC = {5}  # P4
ABSOLUTE_FLOOR = pitch.Pitch("C2").ps
COUNTER_RANGE_SPAN = 12  # search roughly one octave below the melody note


def _candidate_pitch_specs(mc: MeasureChord, key_obj: m21key.Key) -> list[tuple[pitch.Pitch, str]]:
    specs: list[tuple[pitch.Pitch, str]] = [(p, "chord") for p in mc.chord.pitches]
    chord_names = {p.name for p in mc.chord.pitches}
    for p in key_obj.pitches:
        if p.name not in chord_names:
            specs.append((p, "scale"))
    return specs


def _candidates_in_range(specs: list[tuple[pitch.Pitch, str]], lower: float, upper: float):
    seen: dict[float, str] = {}
    for spec_pitch, tag in specs:
        for octave in range(1, 8):
            cand = pitch.Pitch(spec_pitch.name)
            cand.octave = octave
            if lower <= cand.ps <= upper:
                if cand.ps not in seen or tag == "chord":
                    seen[cand.ps] = tag
    results = []
    for ps, tag in seen.items():
        p = pitch.Pitch(ps=ps)
        results.append((p, tag))
    return results


def _consonance_score(counter_pitch: pitch.Pitch, melody_pitch: pitch.Pitch) -> float:
    pc_interval = (melody_pitch.ps - counter_pitch.ps) % 12
    if pc_interval in CONSONANT_PC:
        return 3.0
    if pc_interval in MILD_DISSONANT_PC:
        return 1.0
    return -5.0


def _is_perfect(pc_interval: float) -> bool:
    return pc_interval % 12 in (0, 7)


def _score_candidate(
    cand: pitch.Pitch,
    tag: str,
    melody_pitch: pitch.Pitch,
    prev_counter: pitch.Pitch | None,
    prev_melody: pitch.Pitch | None,
    is_last_note: bool,
) -> float:
    score = _consonance_score(cand, melody_pitch)
    score += 0.8 if tag == "chord" else 0.2

    if prev_counter is not None and prev_melody is not None:
        prev_interval = (prev_melody.ps - prev_counter.ps) % 12
        cur_interval = (melody_pitch.ps - cand.ps) % 12
        mel_dir = melody_pitch.ps - prev_melody.ps
        counter_dir = cand.ps - prev_counter.ps

        if _is_perfect(prev_interval) and _is_perfect(cur_interval):
            same_direction = (mel_dir > 0 and counter_dir > 0) or (mel_dir < 0 and counter_dir < 0)
            if same_direction and prev_interval == cur_interval:
                score -= 6.0  # parallel perfect 5th/8ve

        if mel_dir == 0 or counter_dir == 0:
            score += 0.7  # oblique motion
        elif (mel_dir > 0) != (counter_dir > 0):
            score += 1.5  # contrary motion

        leap = abs(cand.ps - prev_counter.ps)
        score -= leap * 0.15
        if 1 <= leap <= 2:
            score += 1.0

    ideal_gap = 9  # roughly a 6th below the melody by default
    score -= abs((melody_pitch.ps - cand.ps) - ideal_gap) * 0.05

    if is_last_note:
        cur_interval = (melody_pitch.ps - cand.ps) % 12
        if cur_interval in (0, 7):
            score += 2.0

    return score


def _pitch_bounds(melody_ps: float) -> tuple[float, float]:
    upper = melody_ps - 1
    lower = max(upper - COUNTER_RANGE_SPAN, ABSOLUTE_FLOOR)
    return lower, upper


def generate_counter_melody_part(
    melody_measures: list[stream.Measure],
    chord_progression: list[MeasureChord],
    key_obj: m21key.Key,
) -> stream.Part:
    counter_part = stream.Part(id="counter-melody")
    counter_part.partName = "Counter Melody"
    counter_part.insert(0, instrument.Flute())
    counter_part.insert(0, clef.TrebleClef())

    all_notes = [
        n for measure in melody_measures for n in measure.notes
    ]
    last_note_id = id(all_notes[-1]) if all_notes else None

    prev_counter: pitch.Pitch | None = None
    prev_melody: pitch.Pitch | None = None

    for measure, mc in zip(melody_measures, chord_progression):
        new_measure = stream.Measure(number=measure.number)
        for ts in measure.getElementsByClass(meter.TimeSignature):
            new_measure.insert(0, meter.TimeSignature(ts.ratioString))
        for ks in measure.getElementsByClass(m21key.KeySignature):
            new_measure.insert(0, m21key.KeySignature(ks.sharps))

        specs = _candidate_pitch_specs(mc, key_obj)

        for element in measure.notesAndRests:
            if element.isRest:
                new_measure.insert(element.offset, note.Rest(quarterLength=element.quarterLength))
                continue

            melody_pitch = element.pitch
            lower, upper = _pitch_bounds(melody_pitch.ps)
            candidates = _candidates_in_range(specs, lower, upper)
            is_last_note = id(element) == last_note_id

            best_pitch = None
            best_score = float("-inf")
            for cand, tag in candidates:
                s = _score_candidate(cand, tag, melody_pitch, prev_counter, prev_melody, is_last_note)
                if s > best_score:
                    best_score = s
                    best_pitch = cand

            if best_pitch is None:
                # Should not happen (candidates always include chord tones
                # transposed into range), but fall back defensively.
                best_pitch = pitch.Pitch(mc.chord.root().name)
                best_pitch.octave = 3

            new_note = note.Note(best_pitch, quarterLength=element.quarterLength)
            new_measure.insert(element.offset, new_note)

            prev_counter = best_pitch
            prev_melody = melody_pitch

        counter_part.append(new_measure)

    return counter_part
