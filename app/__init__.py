from flask import Flask
from .database import init_db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY="change-this-before-submission",
        DATABASE="data/smartattend.db",
        DATASET_DIR="data/dataset",
        MODEL_DIR="data/models",
        ADMIN_USERNAME="admin",
        ADMIN_PASSWORD="SmartAttend@2026",
        CAMERA_INDEX=0,
        RECOGNITION_THRESHOLD=55.0,
        SAMPLES_PER_STUDENT=40,
    )
    try:
        app.config.from_pyfile("../config.py", silent=True)
    except OSError:
        pass
    if test_config:
        app.config.update(test_config)
    init_db(app)
    from .routes import bp
    app.register_blueprint(bp)
    return app
