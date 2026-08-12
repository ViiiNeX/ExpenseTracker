from flask import Flask
from database import initialize_database
from routes.transactions import transactions_bp
from routes.categories import categories_bp
from routes.users import users_bp

app = Flask(__name__)

app.register_blueprint(transactions_bp)
app.register_blueprint(categories_bp)
app.register_blueprint(users_bp)


if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)