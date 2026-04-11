from flask import Blueprint, request, jsonify
from database.db import get_db_connection
from utils.statement_parser import parse_csv_bytes, parse_pdf_bytes

transactions = Blueprint("transactions", __name__)

# ----------------------------------------------------------------
#  UPLOAD BANK STATEMENT
# ----------------------------------------------------------------
@transactions.route("/transactions/upload", methods=["POST"])
def upload_statement():
    try:
        # 1) Check file exists
        if "file" not in request.files:
            return jsonify({"status": "error", "message": "No file uploaded"}), 400

        file = request.files["file"]
        file_bytes = file.read()
        filename = (file.filename or "").lower()
        content_type = (file.content_type or "").lower()

        # 2) Get user ID
        user_id = request.headers.get("X-User-Id")
        if not user_id:
            return jsonify({"status": "error", "message": "Missing user_id"}), 400

        # 3) Detect file type
        is_csv = filename.endswith(".csv") or "csv" in content_type
        is_pdf = filename.endswith(".pdf") or "pdf" in content_type

        if not (is_csv or is_pdf):
            return jsonify({"status": "error", "message": "Unsupported file type"}), 415

        # 4) Parse file
        rows = parse_csv_bytes(file_bytes) if is_csv else parse_pdf_bytes(file_bytes)

        if not rows:
            return jsonify({"status": "error", "message": "No transactions detected"}), 422

        # 5) Insert into DB
        conn = get_db_connection()
        cursor = conn.cursor()

        inserted = 0

        for r in rows:
            # ---- Insert into TRANSACTIONS table ----
            cursor.execute("""
                INSERT INTO transactions
                (user_id, tx_date, description, amount, type, category)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                r.get("date") or r.get("tx_date"),
                r.get("description"),
                r.get("amount"),
                r.get("type"),
                r.get("category")
            ))

            tx_id = cursor.lastrowid
            inserted += 1

            # ---- AUTO INSERT INTO INVESTMENTS ----
            if r.get("category", "").lower() == "investment":
                cursor.execute("""
                    INSERT INTO investments
                    (user_id, tx_date, instrument, amount, source_tx_id)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    user_id,
                    r.get("date") or r.get("tx_date"),
                    r.get("description"),
                    r.get("amount"),
                    tx_id
                ))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            "status": "success",
            "message": "Uploaded",
            "count": inserted
        }), 200

    except Exception as e:
        print("UPLOAD ERROR:", e)
        return jsonify({"status": "error", "message": str(e)}), 500


# ----------------------------------------------------------------
#  GET ALL TRANSACTIONS
# ----------------------------------------------------------------
@transactions.route("/transactions", methods=["GET"])
def get_transactions():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "Missing user id"}), 400

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT id, tx_date, description, amount, type, category
        FROM transactions
        WHERE user_id = %s
        ORDER BY tx_date DESC
    """, (user_id,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify({"status": "success", "transactions": rows})
