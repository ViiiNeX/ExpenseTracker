from flask import Blueprint, request, jsonify
from database import get_connection
from datetime import date
from contextlib import contextmanager

@contextmanager
def get_db():
    conn = get_connection()

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

transactions_bp = Blueprint("transactions", __name__)
def validate_transaction(data):
    

    if "amount" not in data or "description" not in data or "type" not in data or "category_id" not in data:
        
        return None,None,None,None, "Invalid Input."

    amount = data["amount"]
    

    if not isinstance(amount, (int, float)):
        return None,None,None,None, "Amount must be a number."

    if amount <= 0:
        return None,None,None,None, "Amount Cannot Be Less Or Equal To Zero."

    
    description = data["description"]
    if not isinstance(description, str):
        return None,None,None,None, "Description must be text."
    
    if not description.strip():
        return None,None,None,None, "Description Cannot Be Left Empty."

    
    transaction_type = data["type"]


    if not isinstance(transaction_type, str):
        return None,None,None,None, "Transaction type must be text."

    if transaction_type not in ["income", "expense"]:
        return None,None,None,None, "Invalid transaction type (expense/income)."


    category_id = data["category_id"]

    if not isinstance(category_id, int) or category_id <= 0:
        return None,None,None,None, "Invalid category_id."
    
    return amount,description,transaction_type,category_id,None



@transactions_bp.route("/transactions")
def get_transactions():
    conn = get_connection()
    cursor = conn.cursor()

    query ="""
    SELECT
    transactions.id,
    transactions.amount,
    transactions.description,
    transactions.date,
    transactions.type,
    transactions.category_id,
    categories.name AS category
    FROM transactions
    JOIN categories
    ON transactions.category_id = categories.id

"""
    parameters = []
    conditions = []

    date_filter = request.args.get("date")
    limit = request.args.get("limit")
    transaction_type = request.args.get("type")
    category_id = request.args.get("category_id")
    category = request.args.get("category")

    if category:
        conditions.append("categories.name = ?")
        parameters.append(category)
        
    if category_id:
        try:
            category_id = int(category_id)
        except ValueError:
            conn.close()
            return jsonify({"error": "category_id must be an integer."}), 400

        if category_id <= 0:
            conn.close()
            return jsonify({"error": "category_id must be greater than 0."}), 400

        conditions.append("transactions.category_id = ?")
        parameters.append(category_id)

    if transaction_type:
        if transaction_type not in ["expense","income"]:
            conn.close()
            return jsonify({"error":"Invalid Transaction type Entered (expense/income)."}), 400
        else:
            conditions.append("transactions.type = ?")
            parameters.append(transaction_type)

    if date_filter:
        conditions.append("transactions.date = ?")
        parameters.append(date_filter)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)



    if limit:
        try:
            limit = int(limit)
        except ValueError:
            conn.close()
            return jsonify({"error": "Limit Can Only Be an Integer."}), 400
        if limit <= 0:
            conn.close()
            return jsonify({"error":"Limit Cannot Be less Than or Equal To Zero."}), 400
        
        query += " LIMIT ?"
        parameters.append(limit)

    cursor.execute(query,parameters)
    transactions = cursor.fetchall()


    result = []
    for transaction in transactions:
        result.append(dict(transaction))

    conn.close()

    return jsonify(result)


@transactions_bp.route("/transactions", methods=["POST"])
def add_transaction():
    conn = get_connection()
    cursor = conn.cursor()

    data = request.get_json()
    if not data:
        conn.close()
        return jsonify({"error": "No Json Proivded"}), 400
    
    amount,description,transaction_type,category_id,error = validate_transaction(data)
    if error:
        conn.close()
        return jsonify({"error": error}), 400
    
    transaction_date = date.today().isoformat()
    cursor.execute(
    "SELECT id FROM categories WHERE id = ? AND active = 1",
    (category_id,)
)

    category = cursor.fetchone()

    if not category:
        conn.close()
        return jsonify({"error": "Category was not found."}), 404
    try:

        cursor.execute('''
    INSERT INTO transactions (amount,description,date,type,category_id) VALUES(?,?,?,?,?)
    ''',
    (amount,description,transaction_date,transaction_type,category_id))
        conn.commit()
    
    except Exception:
        conn.rollback()
        conn.close()

        return jsonify({"error": "something went wrong."}), 500

        
    
    conn.close()
    return {"message": "Transaction added successfully"}, 201


@transactions_bp.route("/transactions/<int:transaction_id>")
def get_transaction(transaction_id):
    conn = get_connection()
    cursor = conn.cursor()

    
    cursor.execute('''
SELECT
    transactions.id,
    transactions.amount,
    transactions.description,
    transactions.date,
    transactions.type,
    transactions.category_id,
    categories.name AS category
FROM transactions
JOIN categories
ON transactions.category_id = categories.id
WHERE transactions.id = ?


''', (transaction_id, ))

    transaction = cursor.fetchone()
    conn.close()
    if transaction:
        return jsonify(dict(transaction)), 200
    else:
        return jsonify({"error": "Transaction Was Not Found."}), 404


@transactions_bp.route("/transactions/<int:transaction_id>", methods=["PUT"])
def update_transaction(transaction_id):

    conn = get_connection()
    cursor = conn.cursor()

    data = request.get_json()
    if not data:
        conn.close()
        return jsonify({"error": "No Json Proivded"}), 400

    amount,description,transaction_type,category_id,error = validate_transaction(data)
    if error:
        conn.close()
        return jsonify({"error": error}), 400
    cursor.execute(
    "SELECT id FROM categories WHERE id = ? AND active = 1",
    (category_id,)
)

    category = cursor.fetchone()

    if not category:
        conn.close()
        return jsonify({"error": "Category was not found."}), 404
    
    cursor.execute("UPDATE transactions SET amount = ?, description = ?, type = ?, category_id = ? WHERE id = ?",
                   (amount,description,transaction_type,category_id,transaction_id))
    conn.commit()
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "Transaction wasn't found."}), 404
    conn.close()
    return jsonify({"message": "Transaction Updated Successfully."}), 200


@transactions_bp.route("/transactions/<int:transaction_id>", methods=["DELETE"])
def delete_transaction(transaction_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "Couldn't Find Transaction."}), 404
    
    conn.commit()
    conn.close()

    return jsonify({"message": "Transaction Deleted Successfully."}), 200


@transactions_bp.route("/transactions/summary")
def get_summary():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type = ?", ("income",))
    total_income = cursor.fetchone()[0]
    cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type = ?", ("expense",))
    total_expense = cursor.fetchone()[0]

    balance = total_income - total_expense
    conn.close()
    return jsonify({"total_income":total_income,"total_expense":total_expense,"balance":balance})
