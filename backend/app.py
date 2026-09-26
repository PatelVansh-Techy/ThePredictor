import logging

from app import create_app
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

application = create_app()

if __name__ == "__main__":
    application.run(
        host=settings.host,
        port=settings.port,
        debug=settings.debug,
        threaded=True,
    )
