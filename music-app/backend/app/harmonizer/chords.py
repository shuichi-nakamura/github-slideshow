"""Rule-based diatonic chord progression selection.

For each measure of the melody we score every diatonic triad by how well its
chord tones fit the melody notes actually sung in that measure, then run a
small Viterbi search over the seven diatonic triads so the chosen sequence
also respects common harmonic-function movement (tonic / subdominant /
dominant) instead of picking each measure's chord in isolation.
"""
from __future__ import annotations

from dataclasses import dataclass

from music21 import chord as m21chord
from music21 import key as m21key
from music21 import roman
from music21 import stream

from .key_analysis import build_diatonic_chords, diatonic_numerals

# Harmonic function of each diatonic scale degree (I..vii), same ordering
# for major and minor since the roles map the same way.
_FUNCTION_BY_DEGREE = ["T", "S", "T", "S", "D", "T", "D"]

# Bonus applied when moving from one harmonic function to another. Dominant
# resolving to tonic is the strongest pull; static repetition is mildly
# discouraged so the progression keeps moving.
_TRANSITION_BONUS = {
    ("T", "T"): 0.4,
    ("T", "S"): 1.0,
    ("T", "D"): 0.9,
    ("S", "T"): 0.6,
    ("S", "S"): 0.2,
    ("S", "D"): 1.3,
    ("D", "T"): 1.6,
    ("D", "S"): 0.1,
    ("D", "D"): 0.3,
}
_SAME_CHORD_PENALTY = 0.35


@dataclass
class MeasureChord:
    measure_number: int
    numeral: str
    chord: roman.RomanNumeral


def _measure_pitch_weights(measure: stream.Measure) -> dict[int, float]:
    """Weight each pitch class in ``measure`` by how long it sounds."""
    weights: dict[int, float] = {}
    for n in measure.notes:
        pitches = n.pitches if isinstance(n, m21chord.Chord) else [n.pitch]
        for p in pitches:
            weights[p.pitchClass] = weights.get(p.pitchClass, 0.0) + float(n.quarterLength)
    return weights


def _note_fit_score(weights: dict[int, float], rn: roman.RomanNumeral, scale_pcs: set[int]) -> float:
    chord_pcs = {p.pitchClass for p in rn.pitches}
    root_pc = rn.root().pitchClass
    score = 0.0
    for pc, dur in weights.items():
        if pc == root_pc:
            score += dur * 2.2
        elif pc in chord_pcs:
            score += dur * 1.6
        elif pc in scale_pcs:
            score += dur * 0.6
        else:
            score += dur * 0.05
    return score


def choose_chord_progression(
    melody_measures: list[stream.Measure], key_obj: m21key.Key
) -> list[MeasureChord]:
    """Pick one diatonic triad per measure using a small Viterbi search."""
    if not melody_measures:
        return []

    numerals = diatonic_numerals(key_obj)
    chord_table = build_diatonic_chords(key_obj)
    scale_pcs = {p.pitchClass for p in key_obj.pitches}

    note_fit = [
        {n: _note_fit_score(_measure_pitch_weights(m), chord_table[n], scale_pcs) for n in numerals}
        for m in melody_measures
    ]

    # Strongly prefer landing on the tonic triad itself for the final
    # measure, and the dominant function immediately before it, so the
    # progression ends in a real cadence rather than just "some tonic-ish
    # chord" (e.g. the mediant, which shares tonic function but isn't home).
    last_idx = len(melody_measures) - 1
    tonic_numeral = numerals[0]
    note_fit[last_idx][tonic_numeral] += 4.0
    if last_idx > 0:
        for n in numerals:
            if _FUNCTION_BY_DEGREE[numerals.index(n)] == "D":
                note_fit[last_idx - 1][n] += 1.5

    # Viterbi DP over the 7 diatonic scale-degree states.
    dp: list[dict[str, float]] = [dict(note_fit[0])]
    backtrack: list[dict[str, str]] = [{}]
    for i in range(1, len(melody_measures)):
        prev_scores = dp[i - 1]
        cur_scores: dict[str, float] = {}
        cur_back: dict[str, str] = {}
        for n in numerals:
            best_prev = None
            best_val = float("-inf")
            for pn in numerals:
                func_prev = _FUNCTION_BY_DEGREE[numerals.index(pn)]
                func_cur = _FUNCTION_BY_DEGREE[numerals.index(n)]
                bonus = _TRANSITION_BONUS[(func_prev, func_cur)]
                if pn == n:
                    bonus -= _SAME_CHORD_PENALTY
                val = prev_scores[pn] + bonus
                if val > best_val:
                    best_val = val
                    best_prev = pn
            cur_scores[n] = best_val + note_fit[i][n]
            cur_back[n] = best_prev
        dp.append(cur_scores)
        backtrack.append(cur_back)

    last_scores = dp[-1]
    best_last = max(last_scores, key=last_scores.get)
    chosen = [best_last]
    for i in range(len(melody_measures) - 1, 0, -1):
        chosen.append(backtrack[i][chosen[-1]])
    chosen.reverse()

    return [
        MeasureChord(measure_number=m.number, numeral=n, chord=chord_table[n])
        for m, n in zip(melody_measures, chosen)
    ]
