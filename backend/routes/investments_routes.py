# backend/routes/investments_routes.py
from flask import Blueprint, request, jsonify
from database.db import get_db_connection

investments = Blueprint("investments", __name__)

@investments.route("/investments", methods=["GET"])
def get_investments():
    user_id = request.args.get("user_id")

    if not user_id:
        return jsonify({"status": "error", "message": "Missing user_id"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            tx_date,
            description,
            amount
        FROM transactions
        WHERE user_id = %s
          AND LOWER(category) LIKE '%invest%'
        ORDER BY tx_date DESC
    """, (user_id,))

    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify({
        "status": "success",
        "investments": rows
    }), 200
