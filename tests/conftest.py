from collections.abc import Iterator

import pytest

from intothetree.computer_use.evaluation.server import TestSite


@pytest.fixture
def site() -> Iterator[TestSite]:
    with TestSite() as running:
        yield running
