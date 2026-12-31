import ast
import enum
from collections.abc import Iterable

from plaster import generator
from plaster.models.nodes import NodeMetadata, PropertyMeta


def _node_metadata(properties: dict, label: str = "example") -> NodeMetadata:
    return NodeMetadata(
        label=label,
        associations=set(),
        schema={"properties": properties, "links": []},
        backrefs_dict={label: {}},
        dictionary_version="test",
        plaster_version="test",
    )


def test_enum_type_builds_expected_class_and_members() -> None:
    prop = PropertyMeta(
        "consent_type",
        {"type": "string", "enum": ["Consent by Death", "Consent Exemption"]},
    )

    enum_meta = prop.enum_type

    assert enum_meta is not None
    assert enum_meta.name == "ConsentType"
    assert [(m.name, m.value) for m in enum_meta.members] == [
        ("CONSENT_EXEMPTION", "Consent Exemption"),
        ("CONSENT_BY_DEATH", "Consent by Death"),
    ]


def test_enum_members_sanitize_punctuation_digits_and_collisions() -> None:
    values = [
        "ATAC-Seq",
        "ATAC Seq",
        "2-Pass",
        "Unknown (all)",
        "N/A",
        "ATAC_Seq",
    ]
    prop = PropertyMeta("experimental_strategy", {"enum": values})

    enum_meta = prop.enum_type

    assert enum_meta is not None
    names = [m.name for m in enum_meta.members]
    assert all(name.isidentifier() for name in names)
    assert len(names) == len(set(names))
    assert [m.value for m in enum_meta.members] == sorted(set(values))
    by_value = {m.value: m.name for m in enum_meta.members}
    assert by_value["2-Pass"] == "VALUE_2_PASS"
    assert by_value["Unknown (all)"] == "UNKNOWN_ALL"
    assert by_value["N/A"] == "N_A"
    # Three spellings normalize to ATAC_SEQ; none overwrite one another.
    atac_names = {
        by_value["ATAC-Seq"],
        by_value["ATAC Seq"],
        by_value["ATAC_Seq"],
    }
    assert len(atac_names) == 3


def test_enum_class_names_avoid_node_and_sibling_collisions() -> None:
    meta = _node_metadata(
        {
            "example": {"enum": ["one", "two"]},
            "example-type": {"enum": ["one", "two"]},
        },
        label="example",
    )

    props = list(meta.properties)
    enum_metas = list(meta.enums)

    assert len(props) == 2
    assert len(enum_metas) == 2
    names = [enum_meta.name for enum_meta in enum_metas]
    assert "Example" not in names
    assert len(names) == len(set(names))


def test_rendered_node_uses_enum_values_in_pg_property_and_defines_valid_classes() -> None:
    meta = _node_metadata(
        {
            "consent_type": {
                "type": "string",
                "enum": ["Consent Exemption", "Consent by Death"],
            },
            "strategy": {"type": "string", "enum": ["ATAC-Seq", "ATAC Seq"]},
        }
    )

    rendered = generator.render_template(meta, "node")
    tree = ast.parse(rendered)

    top_level_enums = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.ClassDef)
        and any(isinstance(base, ast.Attribute) and base.attr == "Enum" for base in node.bases)
    }
    assert {"ConsentType", "Strategy"} <= set(top_level_enums)

    example_class = next(
        node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Example"
    )
    consent_method = next(
        node
        for node in example_class.body
        if isinstance(node, ast.FunctionDef) and node.name == "consent_type"
    )
    decorator = next(dec for dec in consent_method.decorator_list if isinstance(dec, ast.Call))
    enum_kw = next(kw for kw in decorator.keywords if kw.arg == "enum")
    assert isinstance(enum_kw.value, ast.Call)
    assert isinstance(enum_kw.value.func, ast.Attribute)
    assert isinstance(enum_kw.value.func.value, ast.Name)
    assert enum_kw.value.func.value.id == "ConsentType"
    assert enum_kw.value.func.attr == "values"

    # Execute only the generated enum class definitions (no ORM needed) and
    # verify values() returns the exact list the decorator receives.
    enum_classes = [
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name in top_level_enums
    ]
    module = ast.Module(body=enum_classes, type_ignores=[])
    namespace = {"enum": enum, "Iterable": Iterable}
    exec(compile(ast.fix_missing_locations(module), "<generated>", "exec"), namespace)

    assert namespace["ConsentType"].values() == [
        "Consent Exemption",
        "Consent by Death",
    ]
    assert namespace["ConsentType"].CONSENT_BY_DEATH.value == "Consent by Death"
    strategy_values = namespace["Strategy"].values()
    assert sorted(strategy_values) == ["ATAC Seq", "ATAC-Seq"]
