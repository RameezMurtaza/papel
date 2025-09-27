from flask import Flask
from dotenv import load_dotenv
from extensions import csrf, supabase
from config import Config
from blueprints.main import bp as main_bp
from blueprints.payments import bp as payments_bp
from blueprints.admin import bp as admin_bp

load_dotenv()

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)

    # Init extensions
    csrf.init_app(app)

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(admin_bp)

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=False)
