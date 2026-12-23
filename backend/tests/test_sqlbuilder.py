import pytest

from app.core.sqlbuilder import Sql, point


def test_numbers_placeholders_in_order() -> None:
    sql = Sql().add("a >= {}", 1).add("b BETWEEN {} AND {}", 2, 3)
    assert sql.where() == "WHERE a >= $1 AND b BETWEEN $2 AND $3"
    assert sql.params == [1, 2, 3]


def test_empty_where() -> None:
    assert Sql().where() == ""


def test_mismatched_values_raise() -> None:
    with pytest.raises(ValueError):
        Sql().add("a = {} and b = {}", 1)


def test_literal_braces_are_not_special() -> None:
    sql = Sql().add("payload @> '{\"k\": 1}'::jsonb AND x = {}", 5)
    assert "$1" in sql.where() and sql.params == [5]


def test_point_is_longitude_first() -> None:
    assert point("$1", "$2") == "ST_SetSRID(ST_MakePoint($1, $2), 4326)::geography"
