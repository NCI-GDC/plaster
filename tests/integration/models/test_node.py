import enum
import pkgutil
from importlib import import_module
from types import ModuleType

from plaster import generator
from plaster.models import schemas


def test_file_pg_edges(graph_classes: ModuleType) -> None:
    """Test file pg edges.

        Given a file node
        When different type of edges exists between
            1. the file nodes and case nodes
            2. the file nodes and other file nodes
        Then _pg_edges should have the correct link information.

    Args:
        graph_classes: All node and edge classes
    """
    # from pg links
    assert graph_classes.File._pg_edges["cases"] == {
        "backref": "files",
        "type": graph_classes.Case,
    }

    assert graph_classes.File._pg_edges["described_cases"] == {
        "backref": "describing_files",
        "type": graph_classes.Case,
    }

    assert graph_classes.File._pg_edges["source_files"] == {
        "backref": "derived_files",
        "type": graph_classes.File,
    }

    assert graph_classes.File._pg_edges["related_files"] == {
        "backref": "parent_files",
        "type": graph_classes.File,
    }

    # from pg backrefs
    assert graph_classes.File._pg_edges["derived_files"] == {
        "backref": "source_files",
        "type": graph_classes.File,
    }

    assert graph_classes.File._pg_edges["parent_files"] == {
        "backref": "related_files",
        "type": graph_classes.File,
    }


def test_enum_values_are_defined_in_enum_classes(graph_classes: ModuleType) -> None:
    case_module = import_module(graph_classes.Case.__module__)

    assert issubclass(case_module.ConsentType, enum.Enum)
    assert case_module.ConsentType.values() == sorted(
        ["Consent by Death", "Consent Exemption", "Consent Waiver", "Informed Consent"]
    )
    assert case_module.ConsentType.CONSENT_BY_DEATH.value == "Consent by Death"
    assert graph_classes.Case.consent_type._enum == case_module.ConsentType.values()


def test_enum_member_names_sanitize_real_dictionary_values(
    graph_classes: ModuleType, test_dictionary
) -> None:
    sample_module = import_module(graph_classes.Sample.__module__)
    expected_values = sorted(
        test_dictionary.schema("sample")["properties"]["sample_type"]["enum"]
    )

    assert issubclass(sample_module.SampleType, enum.Enum)
    assert sample_module.SampleType.values() == expected_values
    assert sample_module.SampleType.ADDITIONAL_NEW_PRIMARY.value == "Additional - New Primary"
    assert sample_module.SampleType.BLOOD_DERIVED_CANCER_BONE_MARROW.value == (
        "Blood Derived Cancer - Bone Marrow"
    )
    assert graph_classes.Sample.sample_type._enum == expected_values


def test_full_gdc_dictionary_enum_classes_import_cleanly(tmp_path, test_data_location) -> None:
    package_name = "full_gdc_enum_models"
    dictionary = schemas.load_dictionary(
        test_data_location / "gdc/2.4.0",
        name="dictionary",
        version="2.4.0",
    )
    package_dir = tmp_path / package_name
    generator.generate(dictionary, str(package_dir), namespace=package_name)

    import sys

    sys.path.insert(0, str(tmp_path))
    try:
        package = import_module(package_name)
        enum_count = 0
        for info in pkgutil.iter_modules(package.__path__):
            if info.name in {"__init__", "helpers"}:
                continue
            module = import_module(f"{package_name}.{info.name}")
            for obj in vars(module).values():
                if (
                    isinstance(obj, type)
                    and issubclass(obj, enum.Enum)
                    and obj.__module__ == module.__name__
                ):
                    enum_count += 1
                    assert isinstance(obj.values(), list)
                    assert all(isinstance(value, str) for value in obj.values())
        assert enum_count > 300
    finally:
        sys.path.remove(str(tmp_path))
