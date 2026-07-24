"""Bass line generation from a chosen chord progression."""
from __future__ import annotations

from music21 import clef
from music21 import instrument
from music21 import key as m21key
from music21 import meter
from music21 import note
from music21 import pitch
from music21 import stream

from .chords import MeasureChord

DEFAULT_BASS_OCTAVE = 2


def _in_octave(p: pitch.Pitch, octave: int) -> pitch.Pitch:
    new_pitch = pitch.Pitch(p.name)
    new_pitch.octave = octave
    return new_pitch


def _measure_duration(measure: stream.Measure) -> float:
    bar_duration = measure.barDuration.quarterLength
    return bar_duration if bar_duration else float(measure.duration.quarterLength)


def _bass_notes_for_measure(mc: MeasureChord, total_duration: float) -> list[note.Note]:
    """Root/fifth rhythmic pattern: keeps the harmony clear while adding motion."""
    root = _in_octave(mc.chord.root(), DEFAULT_BASS_OCTAVE)
    fifth_pitch = mc.chord.fifth if mc.chord.fifth is not None else mc.chord.root().transpose("P5")
    fifth = _in_octave(fifth_pitch, DEFAULT_BASS_OCTAVE)

    if total_duration >= 4:
        half = total_duration / 2
        return [note.Note(root, quarterLength=half), note.Note(fifth, quarterLength=half)]
    if total_duration == 3:
        return [note.Note(root, quarterLength=2), note.Note(fifth, quarterLength=1)]
    if total_duration == 2:
        return [note.Note(root, quarterLength=1), note.Note(fifth, quarterLength=1)]
    return [note.Note(root, quarterLength=total_duration)]


def generate_bass_part(
    melody_measures: list[stream.Measure], chord_progression: list[MeasureChord]
) -> stream.Part:
    bass_part = stream.Part(id="bass")
    bass_part.partName = "Bass"
    bass_part.insert(0, instrument.AcousticBass())
    bass_part.insert(0, clef.BassClef())

    for measure, mc in zip(melody_measures, chord_progression):
        new_measure = stream.Measure(number=measure.number)
        for ts in measure.getElementsByClass(meter.TimeSignature):
            new_measure.insert(0, meter.TimeSignature(ts.ratioString))
        for ks in measure.getElementsByClass(m21key.KeySignature):
            new_measure.insert(0, m21key.KeySignature(ks.sharps))

        total_duration = _measure_duration(measure)
        offset = 0.0
        for bass_note in _bass_notes_for_measure(mc, total_duration):
            new_measure.insert(offset, bass_note)
            offset += bass_note.quarterLength

        bass_part.append(new_measure)

    return bass_part
