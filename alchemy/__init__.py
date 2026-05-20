from __future__ import annotations

import os

from flask import Flask

from .config import Config
from .extensions import db
from .models import ConnectorAccount
from .registry import connector_registry
from .web.routes import web_bp


def create_app(config_object: type[Config] | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object or Config)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    app.register_blueprint(web_bp)

    with app.app_context():
        db.create_all()
        _ensure_connector_accounts()

    return app


def _ensure_connector_accounts() -> None:
    for connector in connector_registry.all():
        account = ConnectorAccount.query.filter_by(name=connector.name).one_or_none()
        if account is None:
            db.session.add(
                ConnectorAccount(
                    name=connector.name,
                    display_name=connector.display_name,
                    auth_type=connector.auth_type,
                    status="not_configured",
                )
            )
    db.session.commit()
