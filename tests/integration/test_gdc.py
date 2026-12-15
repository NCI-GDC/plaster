import pytest

from plaster.models import schemas

pytestmark = pytest.mark.slow


def test_dictionary_loading(test_dict: schemas.Dictionary) -> None:
    assert len(tuple(test_dict.items())) == 81
