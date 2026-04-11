# backend/routes/summary_routes.py
from flask import Blueprint, request, jsonify
from database.db import get_db_connection

summary = Blueprint("summary", __name__)

@summary.route("/summary", methods=["GET"])
def get_summary():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "Missing user_id"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"error": "DB connection failed"}), 500

    cursor = conn.cursor(dictionary=True)

    # =========================
    # TOTAL INCOME & EXPENSE
    # =========================
    cursor.execute("""
        SELECT
            COALESCE(SUM(CASE WHEN type='credit' THEN amount ELSE 0 END),0) AS income,
            COALESCE(SUM(CASE WHEN type='debit' THEN amount ELSE 0 END),0) AS expenses
        FROM transactions
        WHERE user_id=%s
    """, (user_id,))
    totals = cursor.fetchone()

    income = float(totals["income"] or 0)
    expenses = float(totals["expenses"] or 0)
    savings = income - expenses

    # =========================
    # CATEGORY BREAKDOWN
    # =========================
    cursor.execute("""
        SELECT
            COALESCE(category,'Others') AS category,
            COALESCE(SUM(amount),0) AS total
        FROM transactions
        WHERE user_id=%s AND type='debit'
        GROUP BY category
        ORDER BY total DESC
        LIMIT 20
    """, (user_id,))
    cat_rows = cursor.fetchall()
    category_breakdown = {
        r["category"]: float(r["total"]) for r in cat_rows
    }

    # =========================
    # WEEKLY SPENDING (FIXED)
    # =========================
    cursor.execute("""
        SELECT
            YEARWEEK(tx_date, 1) AS year_week,
            MIN(tx_date) AS week_start,
            COALESCE(SUM(amount),0) AS spend
        FROM transactions
        WHERE user_id=%s
          AND type='debit'
          AND tx_date IS NOT NULL
        GROUP BY YEARWEEK(tx_date, 1)
        ORDER BY year_week DESC
        LIMIT 8
    """, (user_id,))

    week_rows = cursor.fetchall()

    weekly_spending = []
    for r in reversed(week_rows):
        weekly_spending.append({
            "week": r["week_start"].strftime("%Y-%m-%d"),
            "spend": float(r["spend"])
        })

    # =========================
    # INVESTMENTS TOTAL
    # =========================
    cursor.execute("""
        SELECT COALESCE(SUM(amount),0) AS invested
        FROM transactions
        WHERE user_id=%s
          AND LOWER(category) LIKE '%%invest%%'
    """, (user_id,))
    inv_row = cursor.fetchone()
    investments = float(inv_row["invested"] or 0)

    cursor.close()
    conn.close()

    return jsonify({
        "status": "success",
        "summary": {
            "income": income,
            "expenses": expenses,
            "savings": savings,
            "investments": investments,
            "category_breakdown": category_breakdown,
            "weekly_spending": weekly_spending
        }
    }), 200
