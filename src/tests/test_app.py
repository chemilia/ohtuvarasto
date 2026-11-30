import sqlite3

import pytest

from src.app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-key",
            "DATABASE": str(tmp_path / "warehouse.sqlite3"),
        }
    )
    with app.test_client() as test_client:
        yield test_client


def create_warehouse(client, name="Main", capacity="10"):
    return client.post(
        "/warehouses",
        data={"name": name, "capacity": capacity},
        follow_redirects=True,
    )


def test_create_and_list_warehouse(client):
    response = create_warehouse(client, name="Central", capacity="12.5")

    assert b"Central" in response.data
    assert b"12.5" in response.data
    assert b"0.0" in response.data


def test_stock_changes_are_limited_to_capacity_and_zero(client, tmp_path):
    create_warehouse(client)
    database_path = tmp_path / "warehouse.sqlite3"

    response = client.post(
        "/warehouses/1/add", data={"amount": "15"}, follow_redirects=True
    )
    assert b"10.0" in response.data

    response = client.post(
        "/warehouses/1/remove", data={"amount": "15"}, follow_redirects=True
    )
    assert b"0.0" in response.data
    with sqlite3.connect(database_path) as database:
        stock = database.execute(
            "SELECT stock FROM warehouses WHERE id = 1"
        ).fetchone()[0]
    assert stock == 0


def test_invalid_warehouse_and_stock_input_is_rejected(client):
    response = create_warehouse(client, name=" ", capacity="-1")
    assert b"No warehouses yet." in response.data

    create_warehouse(client)
    response = client.post(
        "/warehouses/1/add", data={"amount": "-2"}, follow_redirects=True
    )
    assert b"Enter a valid positive amount." in response.data
    assert b"0.0" in response.data


def test_delete_warehouse_removes_it_from_listing_and_database(client, tmp_path):
    create_warehouse(client, name="To delete")
    create_warehouse(client, name="Keep")

    response = client.post("/warehouses/1/delete", follow_redirects=True)

    assert b"To delete" not in response.data
    assert b"Keep" in response.data
    with sqlite3.connect(tmp_path / "warehouse.sqlite3") as database:
        warehouses = database.execute("SELECT name FROM warehouses").fetchall()
    assert warehouses == [("Keep",)]
