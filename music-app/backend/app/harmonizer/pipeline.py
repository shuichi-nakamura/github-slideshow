"""End-to-end orchestration: melody MusicXML in, 3-part arrangement out."""
from __future__ import annotations

from dataclasses import dataclass

from music21 import converter
from music21 import harmony
from music21 import stream

from .bass import generate_bass_part
from .chords import MeasureChord, choose_chord_progression
from .counterpoint import generate_counter_melody_part
from .key_analysis import analyze_key


class HarmonizationError(ValueError):
    """Raised when the input MusicXML cannot be harmonized."""


@dataclass
class HarmonizationResult:
    score: stream.Score
    key_name: str
    chord_progression: list[MeasureChord]

    def chord_symbols(self) -> list[str]:
        return [mc.numeral for mc in self.chord_progression]


def _extract_melody_part(source: stream.Stream) -> stream.Part:
    if isinstance(source, stream.Score):
        parts = source.parts
        if not parts:
            raise HarmonizationError("No parts found in the input MusicXML file.")
        melody = parts[0]
    elif isinstance(source, stream.Part):
        melody = source
    else:
        raise HarmonizationError("Unsupported MusicXML structure: no melody part found.")

    if not melody.hasMeasures():
        melody.makeMeasures(inPlace=True)

    measures = list(melody.getElementsByClass(stream.Measure))
    if not measures or not any(m.notes for m in measures):
        raise HarmonizationError("The melody part contains no notes.")
    return melody


def _add_chord_symbols(melody_part: stream.Part, chord_progression: list[MeasureChord]) -> None:
    measures = list(melody_part.getElementsByClass(stream.Measure))
    for measure, mc in zip(measures, chord_progression):
        cs = harmony.ChordSymbol(root=mc.chord.root().name, kind=mc.chord.quality)
        measure.insert(0, cs)


def harmonize_musicxml(xml_text: str) -> HarmonizationResult:
    try:
        source = converter.parse(xml_text, format="musicxml")
    except Exception as exc:  # music21 raises several distinct parse error types
        raise HarmonizationError(f"Could not parse MusicXML: {exc}") from exc

    melody_part = _extract_melody_part(source)

    key_obj = analyze_key(melody_part)
    measures = list(melody_part.getElementsByClass(stream.Measure))
    chord_progression = choose_chord_progression(measures, key_obj)

    bass_part = generate_bass_part(measures, chord_progression)
    counter_part = generate_counter_melody_part(measures, chord_progression, key_obj)

    melody_out = stream.Part(id="melody")
    melody_out.partName = "Melody"
    for m in measures:
        melody_out.append(m)
    _add_chord_symbols(melody_out, chord_progression)

    result_score = stream.Score()
    if source.metadata is not None:
        result_score.metadata = source.metadata
    result_score.insert(0, melody_out)
    result_score.insert(0, counter_part)
    result_score.insert(0, bass_part)

    return HarmonizationResult(
        score=result_score,
        key_name=str(key_obj),
        chord_progression=chord_progression,
    )
