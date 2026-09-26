from flask import Flask
from flask_cors import CORS

from app.config import settings
from app.routes.chat import chat_bp
from app.routes.health import health_bp
from app.routes.market import market_bp


def create_app():
    app = Flask(__name__)
    CORS(
        app,
        resources={r"/*": {"origins": "*"}},
        methods=["GET", "POST", "OPTIONS", "HEAD"],
        allow_headers=["Content-Type", "Authorization", "Accept", "X-Requested-With"],
    )

    app.register_blueprint(health_bp, url_prefix="/api/health")
    app.register_blueprint(market_bp, url_prefix="/api/market")
    app.register_blueprint(chat_bp, url_prefix="/api/chat")

    @app.get("/")
    def root():
        return {
            "name": "AI Stockbaba Flask Backend",
            "status": "ok",
            "routes": ["/api/health", "/api/chat"],
            "provider": "openrouter",
            "model": settings.openrouter_model,
        }

    return app
