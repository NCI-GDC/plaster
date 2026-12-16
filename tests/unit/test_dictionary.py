from plaster.models import schemas


def test_dictionary_loading(test_dictionary: schemas.Dictionary) -> None:
    assert len(tuple(test_dictionary.items())) == 9
    program = test_dictionary.schema("program")

    assert program["id"] == "program"
    assert program["category"] == "administrative"
    assert program["downloadable"] is False
    assert program["required"]


def test_case_loading(test_dictionary: schemas.Dictionary) -> None:
    case = test_dictionary.schema("case")

    assert case["id"] == "case"
    assert case["category"] == "administrative"
    assert case["downloadable"] is False
    assert case["required"]


def test_project_loading(test_dictionary: schemas.Dictionary) -> None:
    project = test_dictionary.schema("project")

    assert project["id"] == "project"
    assert project["category"] == "administrative"
    assert project["downloadable"] is False


def test_sample_loading(test_dictionary: schemas.Dictionary) -> None:
    sample = test_dictionary.schema("sample")

    assert sample["id"] == "sample"
    assert sample["category"] == "biospecimen"
    assert sample["downloadable"] is False


def test_annotation_loading(test_dictionary: schemas.Dictionary) -> None:
    annotation = test_dictionary.schema("annotation")

    assert annotation["id"] == "annotation"
    assert annotation["category"] == "notation"
    assert annotation["downloadable"] is False
