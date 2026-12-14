from pathlib import Path

import pytest

LAB = Path(__file__).resolve().parent.parent


@pytest.fixture
def cards_dir() -> Path:
    return LAB / "cards"
