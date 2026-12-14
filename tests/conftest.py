from pathlib import Path

import pytest

from s2nonlife.reserving import Triangle

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).parents[1]


@pytest.fixture
def raa() -> Triangle:
    return Triangle.from_csv(FIXTURES / "raa.csv")


@pytest.fixture
def root() -> Path:
    return ROOT
