# backend/app.py
from flask import Flask
from flask_cors import CORS
from routes.auth_routes import auth
from routes.transactions_routes import transactions
from routes.summary_routes import summary
from routes.admin_routes import admin
from routes.investments_routes import investments
from routes.income_routes import income
from routes.suggestions_routes import suggestions



app = Flask(__name__)
CORS(app)

# register blueprints
app.register_blueprint(auth, url_prefix="/api")

app.register_blueprint(transactions, url_prefix="/api")
app.register_blueprint(summary, url_prefix="/api")
app.register_blueprint(investments, url_prefix="/api")
app.register_blueprint(admin)
app.register_blueprint(income, url_prefix="/api")
app.register_blueprint(suggestions, url_prefix="/api")

@app.route("/")
def home():
    return {"message": "Backend Running"}

if __name__ == "__main__":
    app.run(debug=True,port=5000)
