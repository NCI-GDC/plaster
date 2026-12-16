import os
import sys
from collections.abc import Iterator
from importlib import resources
from types import ModuleType

import psqlgraph
import pytest
from click.testing import CliRunner
from psqlgraph import ext
from testcontainers import compose

from plaster import cli
from plaster.models import schemas
from tests.integration import (
    create_versioned_nodes_tables,
    tear_down_graph,
    truncate_versioned_nodes_tables,
    utils,
)


@pytest.fixture(scope="session")
def services() -> Iterator[None]:
    if os.getenv("CI"):
        yield
        return

    with (
        resources.as_file(resources.files("tests.integration") / "docker") as docker_dir,
        compose.DockerCompose(docker_dir, pull=True) as services,
    ):
        os.environ["PG_HOST"] = f"localhost:{services.get_service_port('postgres', 5432)}"

        yield


@pytest.fixture(scope="session")
def cli_runner() -> CliRunner:
    return CliRunner()


@pytest.fixture(scope="session")
def test_dict(test_data_location) -> schemas.Dictionary:
    return schemas.load_dictionary(
        test_data_location / "gdc/2.4.0", version="2.4.0", name="dictionary"
    )


@pytest.fixture(scope="session")
def graph_classes(cli_runner: CliRunner, app_settings: str, tmpdir_factory) -> None:
    tmpdir = tmpdir_factory.mktemp("tmp")
    result = cli_runner.invoke(
        cli.app,
        [
            "-c",
            app_settings,
            "generate",
            "-p",
            "dictionary",
            "-o",
            str(tmpdir / "test_module"),
        ],
    )
    assert result.exit_code == 0, {"stderr": result.stderr, "stdout": result.stdout}

    sys.path.insert(0, str(tmpdir))
    import test_module

    return test_module


@pytest.fixture
def graph_driver(services, graph_classes: ModuleType) -> Iterator[psqlgraph.PsqlGraphDriver]:
    g = utils.get_graph_driver(graph_classes.namespace)
    base = ext.get_orm_base(None)
    if graph_classes.namespace is not None:
        base = ext.get_orm_base(graph_classes.namespace)
    psqlgraph.create_all(g.engine, base=base)

    create_versioned_nodes_tables(g.engine)

    yield g

    truncate_versioned_nodes_tables(g.engine)

    tear_down_graph(g)
