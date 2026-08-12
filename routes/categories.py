from flask import Blueprint, request, jsonify
from database import get_connection
from datetime import date

categories_bp = Blueprint("categories", __name__)

@categories_bp.route("/categories", methods=["POST"])
def add_category():

    conn = get_connection()
    cursor = conn.cursor()

    data = request.get_json()

    if not data:
        conn.close()
        return jsonify({"error": "Invalid Input"})
    
    if "name" not in data or not data["name"]:
        conn.close()
        return jsonify({"error": "Cannot Leave Name Blank"})
    
    name = data["name"]
    
    cursor.execute("INSERT INTO categories (name) VALUES(?)", (name,))

    conn.commit()
    conn.close()
    return jsonify({"message": "Category Added Successfully."}), 201

@categories_bp.route("/categories")
def get_categories():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM categories WHERE active = 1")

    categories = cursor.fetchall()


    result = []

    for category in categories:
        result.append(dict(category))
    conn.close()
    return jsonify(result)

    
@categories_bp.route("/categories/summary")
def get_categories_summary():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
SELECT categories.name AS category,
SUM(transactions.amount) AS total
FROM transactions
JOIN categories
ON transactions.category_id = categories.id
WHERE transactions.type = 'expense'
GROUP BY categories.name

''')
    summary = cursor.fetchall()
    result = []

    
    for asummary in summary:
        result.append(dict(asummary))
    conn.close()
    return jsonify(result)



@categories_bp.route("/categories/<int:category_id>", methods=["DELETE"])
def delete_category(category_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE categories SET active = 0 WHERE id = ?",
        (category_id,)
    )

    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "Couldn't Find Category."}), 404

    conn.commit()
    conn.close()

    return jsonify({"message": "Category Deleted Successfully."}), 200