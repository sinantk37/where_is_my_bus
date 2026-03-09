from flask import Flask
from flask_cors import CORS
from routes.auth import auth_bp
from routes.driver import driver_bp
from routes.passenger import passenger_bp
from routes.admin import admin_bp
app = Flask(__name__)
CORS(app)
app.register_blueprint(auth_bp)
app.register_blueprint(driver_bp)
app.register_blueprint(passenger_bp)
app.register_blueprint(admin_bp)



@app.route('/')
def home():
    return {"message": "Where Is My Bus API Running"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)