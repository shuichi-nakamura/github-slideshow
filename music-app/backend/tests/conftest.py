import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from music21 import key as m21key
from music21 import meter
from music21 import note
from music21 import stream


def make_melody_part(pitch_names: list[str], time_sig: str = "4/4", key_sharps: int = 0) -> stream.Part:
    part = stream.Part()
    part.append(meter.TimeSignature(time_sig))
    part.append(m21key.KeySignature(key_sharps))
    for name in pitch_names:
        part.append(note.Note(name, quarterLength=1))
    part.makeMeasures(inPlace=True)
    return part


def part_to_musicxml(part: stream.Part) -> str:
    score = stream.Score()
    score.insert(0, part)
    out_path = score.write("musicxml")
    return Path(out_path).read_text()


C_MAJOR_SCALE_MELODY = [
    "C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5",
    "C5", "B4", "A4", "G4", "F4", "E4", "D4", "C4",
]


@pytest.fixture
def c_major_melody_part() -> stream.Part:
    return make_melody_part(C_MAJOR_SCALE_MELODY)


@pytest.fixture
def c_major_melody_xml() -> str:
    return part_to_musicxml(make_melody_part(C_MAJOR_SCALE_MELODY))
