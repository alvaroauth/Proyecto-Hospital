from flask import Flask
from flask import render_template
from src.web.handlers import error
from src.core import database
from src.web.controllers.usuarios import usuarios_bp
from src.config import config
from src.config import config

def create_app(env='development', static_folder="../../static"):
    app = Flask(__name__, static_folder=static_folder)

    app.config.from_object(config[env])

    database.init_app(app)

    with app.app_context():   # Esto es para probar el deploy
        database.init_db()

    @app.route('/')
    def home():
        return render_template('home.html')
    """@app.route('/listar_usuarios')
    def listar_usuarios():
        return render_template('listar_usuarios.html')"""

    app.register_error_handler(404, error.not_found)
    app.register_error_handler(401, error.unauthorized)
    app.register_error_handler(500, error.internal_server_error)

    app.register_blueprint(usuarios_bp)

    @app.cli.command('reset-db')
    def reset_db():
        database.reset_db()
        print("Database reset completed.")

    return app