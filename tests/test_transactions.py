import os
import sqlite3

from database import get_connection
from werkzeug.security import check_password_hash

os.environ["DATABASE_PATH"] = "test_expenses.db"

from app import app


def test_get_transactions(client):
    response = client.get("/transactions")

    assert response.status_code == 200


def test_add_transaction(client):
    category_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert category_response.status_code == 201

    categories_response = client.get("/categories")

    assert categories_response.status_code == 200

    categories = categories_response.get_json()
    category_id = categories[0]["id"]

    response = client.post(
        "/transactions",
        json={
            "amount": 25.50,
            "description": "Lunch",
            "type": "expense",
            "category_id": category_id
        }
    )

    assert response.status_code == 201


def test_add_transaction_invalid_amount(client):
    response = client.post(
        "/transactions",
        json={
            "amount": "hello",
            "description": "Lunch",
            "type": "expense",
            "category_id": 1
        }
    )

    assert response.status_code == 400


def test_add_transaction_category_not_found(client):
    response = client.post(
        "/transactions",
        json={
            "amount": 25.50,
            "description": "Lunch",
            "type": "expense",
            "category_id": 9999
        }
    )

    assert response.status_code == 404


def test_get_transaction(client):
    category_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert category_response.status_code == 201

    categories = client.get("/categories").get_json()
    category_id = categories[0]["id"]

    transaction_response = client.post(
        "/transactions",
        json={
            "amount": 25.50,
            "description": "Lunch",
            "type": "expense",
            "category_id": category_id
        }
    )

    assert transaction_response.status_code == 201

    transactions = client.get("/transactions").get_json()
    transaction_id = transactions[0]["id"]

    response = client.get(f"/transactions/{transaction_id}")

    assert response.status_code == 200

    data = response.get_json()

    assert data["description"] == "Lunch"
    assert data["amount"] == 25.50


def test_update_transaction(client):
    category_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert category_response.status_code == 201

    category_id = client.get("/categories").get_json()[0]["id"]

    transaction_response = client.post(
        "/transactions",
        json={
            "amount": 25.50,
            "description": "Lunch",
            "type": "expense",
            "category_id": category_id
        }
    )

    assert transaction_response.status_code == 201

    transaction_id = client.get("/transactions").get_json()[0]["id"]

    response = client.put(
        f"/transactions/{transaction_id}",
        json={
            "amount": 40.00,
            "description": "Dinner",
            "type": "expense",
            "category_id": category_id
        }
    )

    assert response.status_code == 200

    updated = client.get(
        f"/transactions/{transaction_id}"
    ).get_json()

    assert updated["amount"] == 40.00
    assert updated["description"] == "Dinner"

def test_delete_transaction(client):
    category_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert category_response.status_code == 201

    category_id = client.get("/categories").get_json()[0]["id"]

    transaction_response = client.post(
        "/transactions",
        json={
            "amount": 25.50,
            "description": "Lunch",
            "type": "expense",
            "category_id": category_id
        }
    )

    assert transaction_response.status_code == 201

    transaction_id = client.get("/transactions").get_json()[0]["id"]

    response = client.delete(
        f"/transactions/{transaction_id}"
    )

    assert response.status_code == 200

    response = client.get(
        f"/transactions/{transaction_id}"
    )

    assert response.status_code == 404


def test_add_category(client):
    response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert response.status_code == 201

    categories = client.get("/categories").get_json()

    assert len(categories) == 1
    assert categories[0]["name"] == "Food"
    assert categories[0]["active"] == 1


def test_delete_category(client):
    response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert response.status_code == 201

    categories = client.get("/categories").get_json()
    category_id = categories[0]["id"]

    response = client.delete(
        f"/categories/{category_id}"
    )

    assert response.status_code == 200

    categories = client.get("/categories").get_json()

    assert len(categories) == 0


def test_transaction_with_deleted_category(client):
    response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert response.status_code == 201

    category_id = client.get("/categories").get_json()[0]["id"]

    response = client.delete(
        f"/categories/{category_id}"
    )

    assert response.status_code == 200

    response = client.post(
        "/transactions",
        json={
            "amount": 25.50,
            "description": "Lunch",
            "type": "expense",
            "category_id": category_id
        }
    )

    assert response.status_code == 404


def test_transaction_summary(client):
    response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert response.status_code == 201

    category_id = client.get("/categories").get_json()[0]["id"]

    client.post(
        "/transactions",
        json={
            "amount": 100,
            "description": "Salary",
            "type": "income",
            "category_id": category_id
        }
    )

    client.post(
        "/transactions",
        json={
            "amount": 30,
            "description": "Lunch",
            "type": "expense",
            "category_id": category_id
        }
    )

    client.post(
        "/transactions",
        json={
            "amount": 20,
            "description": "Dinner",
            "type": "expense",
            "category_id": category_id
        }
    )

    response = client.get("/transactions/summary")

    assert response.status_code == 200

    data = response.get_json()

    assert data["total_income"] == 100
    assert data["total_expense"] == 50
    assert data["balance"] == 50


def test_category_summary(client):
    food_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert food_response.status_code == 201

    transport_response = client.post(
        "/categories",
        json={"name": "Transport"}
    )

    assert transport_response.status_code == 201

    categories = client.get("/categories").get_json()

    food_id = next(
        category["id"]
        for category in categories
        if category["name"] == "Food"
    )

    transport_id = next(
        category["id"]
        for category in categories
        if category["name"] == "Transport"
    )

    client.post(
        "/transactions",
        json={
            "amount": 30,
            "description": "Lunch",
            "type": "expense",
            "category_id": food_id
        }
    )

    client.post(
        "/transactions",
        json={
            "amount": 20,
            "description": "Dinner",
            "type": "expense",
            "category_id": food_id
        }
    )

    client.post(
        "/transactions",
        json={
            "amount": 50,
            "description": "Bus",
            "type": "expense",
            "category_id": transport_id
        }
    )

    response = client.get("/categories/summary")

    assert response.status_code == 200

    data = response.get_json()

    food = next(item for item in data if item["category"] == "Food")
    transport = next(
        item for item in data
        if item["category"] == "Transport"
    )

    assert food["total"] == 50
    assert transport["total"] == 50

def test_add_transaction_no_json(client):
    response = client.post(
        "/transactions",
        json={}
    )

    assert response.status_code == 400


def test_invalid_transaction_amount(client):
    category_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert category_response.status_code == 201

    category_id = client.get("/categories").get_json()[0]["id"]

    for amount in [0, -25]:
        response = client.post(
            "/transactions",
            json={
                "amount": amount,
                "description": "Invalid",
                "type": "expense",
                "category_id": category_id
            }
        )

        assert response.status_code == 400


def test_invalid_transaction_type(client):
    category_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert category_response.status_code == 201

    category_id = client.get("/categories").get_json()[0]["id"]

    response = client.post(
        "/transactions",
        json={
            "amount": 25,
            "description": "Lunch",
            "type": "banana",
            "category_id": category_id
        }
    )

    assert response.status_code == 400


def test_missing_transaction_fields(client):
    response = client.post(
        "/transactions",
        json={
            "amount": 25,
            "description": "Lunch"
        }
    )

    assert response.status_code == 400


def test_empty_transaction_description(client):
    category_response = client.post(
        "/categories",
        json={"name": "Food"}
    )

    assert category_response.status_code == 201

    category_id = client.get("/categories").get_json()[0]["id"]

    response = client.post(
        "/transactions",
        json={
            "amount": 25,
            "description": "",
            "type": "expense",
            "category_id": category_id
        }
    )

    assert response.status_code == 400


def test_invalid_category_id(client):
    response = client.post(
        "/transactions",
        json={
            "amount": 25,
            "description": "Lunch",
            "type": "expense",
            "category_id": -1
        }
    )

    assert response.status_code == 400


def test_category_not_found(client):
    response = client.get("/transactions/9999")

    assert response.status_code == 404


def test_transaction_not_found(client):
    response = client.get("/transactions/9999")

    assert response.status_code == 404


def test_delete_transaction_not_found(client):
    response = client.delete("/transactions/9999")

    assert response.status_code == 404


def test_update_transaction_not_found(client):
    response = client.put(
        "/transactions/9999",
        json={
            "amount": 25,
            "description": "Lunch",
            "type": "expense",
            "category_id": 1
        }
    )

    assert response.status_code in [400, 404]


    def test_register_user(client):
        response = client.post(
            "/users/register",
            json={
                "username": "Ahmed",
                "password": "password123"
            }
        )

        assert response.status_code == 201

        data = response.get_json()
        assert data["message"] == "User registered successfully."

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT username, password FROM users WHERE username = ?",
            ("Ahmed",)
        )

        user = cursor.fetchone()
        conn.close()

        assert user is not None
        assert user["username"] == "Ahmed"
        assert user["password"] != "password123"
        assert check_password_hash(user["password"], "password123")


def test_register_user_no_json(client):
    response = client.post("/users/register")

    assert response.status_code == 400
    assert response.get_json()["error"] == "Json Not Found."



def test_register_user_missing_fields(client):
    response = client.post(
        "/users/register",
        json={
            "username": "Ahmed"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Username and password are required."


def test_register_user_missing_username(client):
    response = client.post(
        "/users/register",
        json={
            "password": "password123"
        }
    )
    assert response.status_code == 400


def test_register_user_invalid_username(client):
    response = client.post(
        "/users/register",
        json={
            "username": 123,
            "password": "password123"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Username must Be a string"


def test_register_user_empty_username(client):
    response = client.post(
        "/users/register",
        json={
            "username": "",
            "password": "password123"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Username Cannot Be left Empty."


def test_register_user_invalid_password(client):
    response = client.post(
        "/users/register",
        json={
            "username": "Ahmed",
            "password": 123456
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Password must Be a string"


def test_register_user_empty_password(client):
    response = client.post(
        "/users/register",
        json={
            "username": "Ahmed",
            "password": ""
        }
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Password Cannot Be left Empty."


def test_register_duplicate_username(client):
    client.post(
        "/users/register",
        json={
            "username": "Ahmed",
            "password": "password123"
        }
    )

    response = client.post(
        "/users/register",
        json={
            "username": "Ahmed",
            "password": "anotherpassword"
        }
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == "Username already exists."