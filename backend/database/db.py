import mysql.connector
from mysql.connector import Error

def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="finance_db"
        )
        return conn
    except Error as e:
        print("MySQL Connection Error:", e)
        return None
