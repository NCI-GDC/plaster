import logging
import os
import pathlib
import sys

import click

from plaster import VERSION, config, generator
from plaster.models import schemas

logger: logging.Logger


@click.group()
@click.pass_context
@click.version_option(VERSION)
@click.option(
    "-c",
    "--config-file",
    type=click.Path(exists=True),
    default=None,
    help="Path to config file (defaults to plaster.toml in the current directory)",
)
def app(ctx: click.Context, config_file: str | None) -> None:
    """Entry script."""
    global logger

    # pass context
    if config_file is not None:
        ctx.obj = config.load_config(config_file)
    elif os.path.isfile(config.DEFAULT_SETTINGS_FILE):
        ctx.obj = config.load_config()
    else:
        # Commands that do not need a config file (echo, generate-no-profile) can still
        # run; commands that do need one report a clear error.
        ctx.obj = None
    logger = logging.getLogger(__name__)


@app.command(name="echo", help="Simple ping functionality")
def echo() -> None:
    logger.info("Echo requested")


@app.command(name="generate", help="Generate source code")
@click.option("-p", "--profile", type=str, help="Name of the profile to generate")
@click.option(
    "-o", "--output-dir", type=click.Path(), help="Output directory to generate source"
)
@click.option(
    "-s",
    "--schema-dir",
    type=click.Path(),
    default=None,
    help="Output directory for partial schema",
)
@click.pass_obj
def generate(
    cfg: config.PlasterConfig | None, profile: str, output_dir: str, schema_dir: str | None
) -> None:
    if cfg is None:
        raise click.UsageError(
            f"Config file '{config.DEFAULT_SETTINGS_FILE}' not found. "
            "Use '-c/--config-file' to specify a config file."
        )

    profile_cfg = cfg.get_profile(profile)
    if not profile_cfg:
        raise ValueError(f"Unrecognized profile {profile} entered")
    namespace = profile_cfg.get("namespace")
    dictionary = schemas.load_dictionary(
        pathlib.Path(profile_cfg["local_directory"]),
        name=profile,
        version=profile_cfg.get("version", "master"),
    )

    if dictionary is None:
        logger.error(f"Could not load dictionary for {profile_cfg}")
        sys.exit("Dictionary not loaded")

    generator.generate(dictionary, output_dir, namespace=namespace)

    if schema_dir is not None:
        generator.write_partial_schema(dictionary, schema_dir)


@app.command(name="generate-no-profile", help="Generate source code")
@click.option("--dict-name", help="dictionary name, used by psqlgml", default="gdcdictionary")
@click.option("--dict-version", help="dictionary version, used by psqlgml", required=True)
@click.option("-n", "--namespace", help="dictionary namespace, used by plaster", default=None)
@click.option(
    "-i",
    "--input-dir",
    help="dictionary base location, used by psqlgml",
    type=click.Path(),
    default=os.getcwd(),
)
@click.option(
    "-o", "--output-dir", type=click.Path(), help="Output directory to generate source"
)
@click.option(
    "-s",
    "--schema-dir",
    type=click.Path(),
    default=None,
    help="Output directory for partial schema",
)
def generate_without_profile(
    dict_name: str,
    dict_version: str,
    input_dir: str,
    output_dir: str,
    schema_dir: str | None,
    namespace: str | None,
) -> None:
    dictionary = schemas.load_dictionary(
        pathlib.Path(input_dir),
        name=dict_name,
        version=dict_version,
    )

    if dictionary is None:
        logger.error(
            f"Could not load dictionary for name={dict_name}, "
            f"version={dict_version}, "
            f"path={input_dir}"
        )
        sys.exit("Dictionary not loaded")

    generator.generate(dictionary, output_dir, namespace=namespace)

    if schema_dir is not None:
        generator.write_partial_schema(dictionary, schema_dir)


if __name__ == "__main__":
    app()
