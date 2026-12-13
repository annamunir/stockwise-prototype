import pytest

from app import create
from business.rules import valid
from data.store import connect


def test_boolean_output():
    assert not valid(
        dict(low=0, prediction=True, high=2, confidence=0.8, version="test")
    )


def test_stale_rule(tmp_path):
    path = tmp_path / "db"
    client = create(path, "off").test_client()
    client.post("/run/SK01/Main", data={"days": 7})
    client.post("/item/SK01/Main", data={"level": 1, "batch": 30})
    response = client.post("/review/1", data={"action": "Accept"})
    assert response.status_code == 400
    assert not connect(path).execute("select * from material_request").fetchall()


def test_invalid_version():
    with pytest.raises(ValueError):
        from business.rules import number

        number("0")
