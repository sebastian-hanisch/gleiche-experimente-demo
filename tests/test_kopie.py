"""Kopierte Dateien: gex_rng.py ist die Vorlage tools/templates/rng_splitmix64_exact.py aus dem Website-Repo, modul_frisch.py die
des Portfolios. Der Vergleich überspringt sich, wenn die Quelle nicht neben diesem Repo liegt (etwa in der CI)."""

from pathlib import Path

import pytest

import gex_rng

ROOT = Path(__file__).resolve().parent.parent
RNG_SOURCE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
FRISCH_SOURCE = ROOT.parent / "blockplan-demo" / "modul_frisch.py"


def lines(path: Path) -> list:
    return path.read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("copy, source", [("gex_rng.py", RNG_SOURCE), ("modul_frisch.py", FRISCH_SOURCE)])
def test_copy_equals_its_source_if_present(copy, source):
    if not source.exists():
        pytest.skip(f"{source.name} liegt nicht neben diesem Repo")
    assert lines(ROOT / copy) == lines(source)


def test_generator_matches_the_published_splitmix64_sequence():
    """Referenzwerte von SplitMix64 für den Zustand 0 (unabhängig von dieser Datei bekannt)."""
    rng = gex_rng.SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_choice_respects_the_cumulative_probabilities():
    class Fixed(gex_rng.SplitMix64):
        def __init__(self, u):
            super().__init__(0)
            self.u = u

        def random(self):
            return self.u

    assert [Fixed(u).choice((0.3, 0.5, 0.2)) for u in (0.0, 0.2999, 0.3, 0.7999, 0.8, 0.9999)] == [0, 0, 1, 1, 2, 2]
