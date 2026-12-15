import dataclasses
import itertools
import logging
import pathlib
from collections.abc import Iterable, Iterator, Mapping
from typing import Any, TypedDict

import jsonref
import yaml

logger = logging.getLogger(__name__)
METAFILES = ("metaschema.yaml", "_terms.yaml", "_terms_enum.yaml", "_definitions.yaml")


class Link(TypedDict):
    exclusive: bool
    required: bool
    name: str
    label: str
    target_type: str
    backref: str
    multiplicity: str
    subgroup: list["Link"]


@dataclasses.dataclass(frozen=True)
class Association:
    """An edge between two node types

    Fields:
        src: label for source node type
        dst: label for destination node type
        label: label for this edge, eg member_of
        name: A unique name for the edge
        is_reference: True if it is a backref
    """

    src: str
    dst: str
    label: str
    name: str
    backref: str | None = None
    is_reference: bool = False


def _extract_association(src: str, links: Iterable[Link]) -> Iterator[Association]:
    for link in links:
        if "name" in link:
            dst = link["target_type"]
            label = link["label"]
            name = link["name"]
            backref = link["backref"]

            yield Association(src, dst, label, name, backref=backref)
            yield Association(dst, src, "", backref, is_reference=True)

        yield from _extract_association(src, link.get("subgroup", ()))


class Dictionary:
    def __init__(self, dictionary: dict[str, dict[str, Any]], name: str, version: str) -> None:
        self._associations = frozenset(
            itertools.chain.from_iterable(
                _extract_association(label, schema.get("links", ()))
                for label, schema in dictionary.items()
            )
        )
        self._dictionary = dictionary
        self._name = name
        self._version = version

    @property
    def associations(self) -> frozenset[Association]:
        return self._associations

    @property
    def name(self) -> str:
        return self._name

    @property
    def version(self) -> str:
        return self._version

    def associations_by_src(self, label: str) -> frozenset[Association]:
        return frozenset(a for a in self.associations if a.src == label)

    def schema(self, label: str) -> dict[str, Any]:
        return self._dictionary[label]

    def items(self) -> Iterable[tuple[str, dict[str, Any]]]:
        return self._dictionary.items()


def _load_schema(data: bytes) -> Mapping[str, Any]:
    def refs_to_str(item: Mapping[str, Any]) -> Mapping[str, Any]:
        copy = {}
        for key, value in item.items():
            if key == "$ref":
                copy[key] = value[0] if isinstance(value, list) else value
            elif isinstance(value, list):
                copy[key] = [refs_to_str(i) if isinstance(i, dict) else i for i in value]
            elif isinstance(value, dict):
                copy[key] = refs_to_str(value)
            else:
                copy[key] = value
        return copy

    return refs_to_str(yaml.safe_load(data))


def load_dictionary(path: pathlib.Path, name: str, version: str) -> Dictionary:
    raw_schemas = {f.name: _load_schema(f.read_bytes()) for f in path.glob("*.yaml")}
    schemas = (
        jsonref.replace_refs(
            raw_schema,
            loader=lambda p: raw_schemas.get(p, {}),
            merge_props=True,
            proxies=False,
            lazy_load=False,
        )
        for name, raw_schema in raw_schemas.items()
        if name not in METAFILES
    )

    return Dictionary(dictionary={s["id"]: s for s in schemas}, name=name, version=version)
