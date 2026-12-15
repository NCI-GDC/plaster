import pathlib
from collections.abc import Iterator
from importlib import resources

import pytest

from plaster import config
from plaster.models import schemas


@pytest.fixture(scope="session")
def app_settings() -> Iterator[pathlib.Path]:
    with resources.as_file(resources.files("tests").joinpath("plaster-test.toml")) as p:
        yield p


@pytest.fixture(scope="session")
def plaster_config(app_settings: pathlib.Path) -> config.PlasterConfig:
    return config.load_config(app_settings)


@pytest.fixture(scope="session")
def test_data_location() -> Iterator[pathlib.Path]:
    with resources.as_file(resources.files("tests").joinpath("data")) as p:
        yield p


@pytest.fixture(scope="session", name="test_dictionary")
def dictionary(plaster_config, test_data_location) -> schemas.Dictionary:
    return schemas.load_dictionary(
        test_data_location / "dictionary/0.1.0", version="0.1.0", name="dictionary"
    )
