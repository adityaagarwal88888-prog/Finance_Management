from flask import Blueprint, request, jsonify
from database.db import get_db_connection

admin = Blueprint("admin", __name__, url_prefix="/api/admin")

def get_user_id_from_token(req):
    auth = req.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        return None

    token = auth.split(" ")[1]
    try:
        return int(token.split("-")[1])
    except:
        return None

def is_admin(req):
    return req.headers.get("X-Role") == "admin"

# ----------------------------
# VIEW ALL USERS
# ----------------------------
@admin.route("/users", methods=["GET"])
def get_users():
    if not is_admin(request):
        return jsonify({"error": "Unauthorized"}), 403

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id, name, email, role FROM users")
    users = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify({"status": "success", "users": users})

# ----------------------------
# DELETE USER
# ----------------------------
@admin.route("/delete-user/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    if not is_admin(request):
        return jsonify({"error": "Unauthorized"}), 403

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"status": "success"})
@admin.route("/stats", methods=["GET"])
def admin_stats():
    if not is_admin(request):
        return jsonify({"error": "Unauthorized"}), 403

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT COUNT(*) AS total_users FROM users")
    users = cur.fetchone()["total_users"]

    cur.execute("SELECT COUNT(*) AS total_txns FROM transactions")
    txns = cur.fetchone()["total_txns"]

    cur.execute("SELECT COUNT(*) AS total_investments FROM investments")
    investments = cur.fetchone()["total_investments"]

    cur.execute("SELECT IFNULL(SUM(amount),0) AS total_amount FROM transactions")
    amount = cur.fetchone()["total_amount"]

    cur.close()
    conn.close()

    return jsonify({
        "status": "success",
        "stats": {
            "users": users,
            "transactions": txns,
            "investments": investments,
            "amount": float(amount)
        }
    })
