from flask import Blueprint, request, jsonify
from database.db import get_db_connection

suggestions = Blueprint("suggestions", __name__)

@suggestions.route("/suggestions", methods=["GET"])
def get_suggestions():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"status": "error", "message": "Missing user_id"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # =====================================================
    # 1. TOTALS FROM TRANSACTIONS
    # =====================================================
    cursor.execute("""
        SELECT
            COALESCE(SUM(CASE WHEN type='credit' THEN amount ELSE 0 END),0) AS income,
            COALESCE(SUM(CASE WHEN type='debit' THEN amount ELSE 0 END),0) AS expenses
        FROM transactions
        WHERE user_id=%s
    """, (user_id,))
    tx = cursor.fetchone()

    detected_income = float(tx["income"] or 0)
    expenses = float(tx["expenses"] or 0)

    # =====================================================
    # 2. MANUAL INCOME (FALLBACK)
    # =====================================================
    cursor.execute("""
        SELECT monthly_income
        FROM manual_income
        WHERE user_id=%s
    """, (user_id,))
    row = cursor.fetchone()
    manual_income = float(row["monthly_income"]) if row else 0

    # FINAL INCOME DECISION
    if detected_income > 0:
        income = detected_income
        income_source = "detected"
    else:
        income = manual_income
        income_source = "manual"

    # =====================================================
    # 3. INVESTMENTS TOTAL
    # =====================================================
    cursor.execute("""
        SELECT COALESCE(SUM(amount),0) AS invested
        FROM transactions
        WHERE user_id=%s
          AND LOWER(category) LIKE '%%invest%%'
    """, (user_id,))
    invested = float(cursor.fetchone()["invested"] or 0)

    # Check prior investment behavior
    cursor.execute("""
        SELECT COUNT(*) AS cnt
        FROM transactions
        WHERE user_id=%s
          AND LOWER(category) LIKE '%%invest%%'
    """, (user_id,))
    invested_count = cursor.fetchone()["cnt"] or 0
    has_invested_before = invested_count >= 3

    cursor.close()
    conn.close()

    # =====================================================
    # 4. GENERATE SUGGESTIONS
    # =====================================================
    advice = []

    # ---- Income missing warning ----
    if detected_income == 0 and manual_income == 0:
        advice.append({
            "type": "warning",
            "message": "No income detected. Please add your monthly income manually to receive accurate suggestions."
        })

    # ---- Spending advice ----
    if income > 0:
        spend_ratio = expenses / income

        if spend_ratio > 0.85:
            advice.append({
                "type": "danger",
                "message": "Critical alert: Expenses exceed 85% of your income. Immediate budgeting is recommended."
            })
        elif spend_ratio > 0.7:
            advice.append({
                "type": "warning",
                "message": "High spending detected. Try following the 50-30-20 budgeting rule."
            })
        elif spend_ratio > 0.4:
            advice.append({
                "type": "info",
                "message": "Your spending is balanced. Minor optimizations can improve savings."
            })
        else:
            advice.append({
                "type": "success",
                "message": "Excellent spending discipline! Keep it up."
            })

        # ---- Investment advice ----
        invest_ratio = invested / income

        if invest_ratio == 0:
            advice.append({
                "type": "investment",
                "message": "No investments detected. Start with a low-risk SIP or index fund."
            })
        elif invest_ratio < 0.1:
            advice.append({
                "type": "investment",
                "message": "Your investments are below 10% of income. Increasing SIP contributions is recommended."
            })
        elif invest_ratio < 0.3:
            advice.append({
                "type": "success",
                "message": "Healthy investment habit. Consider diversification for better returns."
            })
        else:
            advice.append({
                "type": "success",
                "message": "Excellent investment discipline! Focus on long-term wealth growth."
            })

        # ---- Historical behavior insight ----
        if has_invested_before:
            advice.append({
                "type": "info",
                "message": "Based on your past investments, consistency matters more than timing the market."
            })

    # =====================================================
    # 5. RESPONSE
    # =====================================================
    return jsonify({
        "status": "success",
        "data": {
            "income_used": income,
            "income_source": income_source,
            "expenses": expenses,
            "invested": invested,
            "suggestions": advice
        }
    }), 200
