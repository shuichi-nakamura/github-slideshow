import pytest
from music21 import converter
from music21 import stream

from app.harmonizer import HarmonizationError, harmonize_musicxml


def test_harmonize_produces_three_parts(c_major_melody_xml):
    result = harmonize_musicxml(c_major_melody_xml)
    part_names = [p.partName for p in result.score.parts]
    assert part_names == ["Melody", "Counter Melody", "Bass"]


def test_harmonize_reports_detected_key(c_major_melody_xml):
    result = harmonize_musicxml(c_major_melody_xml)
    assert "major" in result.key_name or "minor" in result.key_name


def test_chord_progression_length_matches_measure_count(c_major_melody_xml):
    result = harmonize_musicxml(c_major_melody_xml)
    melody_part = result.score.parts[0]
    n_measures = len(list(melody_part.getElementsByClass(stream.Measure)))
    assert len(result.chord_progression) == n_measures


def test_output_musicxml_round_trips(c_major_melody_xml, tmp_path):
    result = harmonize_musicxml(c_major_melody_xml)
    out_file = tmp_path / "out.musicxml"
    result.score.write("musicxml", fp=str(out_file))
    reparsed = converter.parse(str(out_file))
    assert len(reparsed.parts) == 3


def test_invalid_input_raises_harmonization_error():
    with pytest.raises(HarmonizationError):
        harmonize_musicxml("this is not musicxml")


def test_empty_melody_raises_harmonization_error():
    empty_score = stream.Score()
    empty_score.insert(0, stream.Part())
    xml_text = empty_score.write("musicxml")
    from pathlib import Path

    with pytest.raises(HarmonizationError):
        harmonize_musicxml(Path(xml_text).read_text())
