# backend/routes/income_routes.py
from flask import Blueprint, request, jsonify
from database.db import get_db_connection

income = Blueprint("income", __name__)

# ----------------------------------------
# GET MANUAL INCOME
# ----------------------------------------
@income.route("/income", methods=["GET"])
def get_income():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"status": "error", "message": "Missing user_id"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT monthly_income
        FROM manual_income
        WHERE user_id = %s
    """, (user_id,))

    row = cursor.fetchone()
    cursor.close()
    conn.close()

    return jsonify({
        "status": "success",
        "monthly_income": float(row["monthly_income"]) if row else 0
    })


# ----------------------------------------
# SAVE / UPDATE MANUAL INCOME
# ----------------------------------------
@income.route("/income", methods=["POST"])
def save_income():
    data = request.json or {}
    user_id = data.get("user_id")
    monthly_income = data.get("monthly_income")

    if not user_id or monthly_income is None:
        return jsonify({"status": "error", "message": "Invalid data"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO manual_income (user_id, monthly_income)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE
        monthly_income = VALUES(monthly_income)
    """, (user_id, monthly_income))

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({
        "status": "success",
        "message": "Income saved successfully"
    })
