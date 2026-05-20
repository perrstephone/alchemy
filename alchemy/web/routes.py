from __future__ import annotations

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from alchemy.connectors.base import SyncResult
from alchemy.extensions import db
from alchemy.models import ConnectorAccount, EncryptedCredential, SyncRun
from alchemy.processing.analytics import compute_dashboard_metrics
from alchemy.processing.imports import parse_import
from alchemy.processing.sync import SyncWorker, persist_sync_result
from alchemy.registry import connector_registry
from alchemy.security import CredentialVault

web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def dashboard():
    metrics = compute_dashboard_metrics()
    accounts = ConnectorAccount.query.order_by(ConnectorAccount.display_name).all()
    sync_runs = SyncRun.query.order_by(SyncRun.started_at.desc()).limit(8).all()
    return render_template(
        "dashboard.html", metrics=metrics, accounts=accounts, sync_runs=sync_runs
    )


@web_bp.get("/connectors")
def connectors():
    accounts = ConnectorAccount.query.order_by(ConnectorAccount.display_name).all()
    stored = {
        item.connector_name
        for item in EncryptedCredential.query.with_entities(
            EncryptedCredential.connector_name
        ).all()
    }
    return render_template("connectors.html", accounts=accounts, stored=stored)


@web_bp.post("/connectors/<connector_name>/credentials")
def save_credentials(connector_name: str):
    connector = connector_registry.get(connector_name)
    payload = {
        key: value
        for key, value in request.form.items()
        if value and key not in {"csrf_token"}
    }
    CredentialVault().save(connector_name, payload)
    ok, message = connector.health_check(payload)
    account = ConnectorAccount.query.filter_by(name=connector_name).one()
    account.status = "configured" if ok else "not_configured"
    account.last_error = None if ok else message
    db.session.commit()
    flash(message)
    return redirect(url_for("web.connectors"))


@web_bp.post("/connectors/<connector_name>/sync")
def sync_connector(connector_name: str):
    run = SyncWorker().run_connector(connector_name)
    if run.status == "success":
        flash(f"{connector_name} sync completed: {run.records_written} new records.")
    else:
        flash(f"{connector_name} sync failed: {run.error}")
    return redirect(url_for("web.dashboard"))


@web_bp.post("/connectors/<connector_name>/import")
def import_connector(connector_name: str):
    uploaded = request.files.get("import_file")
    if uploaded is None or not uploaded.filename:
        flash("Choose a CSV or JSON file to import.")
        return redirect(url_for("web.connectors"))
    records = parse_import(connector_name, uploaded.filename, uploaded.read())
    written = persist_sync_result(connector_name, SyncResult(records=records))
    account = ConnectorAccount.query.filter_by(name=connector_name).one()
    account.status = "configured"
    account.last_error = None
    db.session.commit()
    flash(f"Imported {written} new {connector_name} records.")
    return redirect(url_for("web.dashboard"))


@web_bp.post("/spotify/connect")
def spotify_connect():
    credentials = CredentialVault().load("spotify")
    client_id = request.form.get("client_id") or credentials.get("client_id")
    if not client_id:
        flash("Enter a Spotify client ID before starting OAuth.")
        return redirect(url_for("web.connectors"))
    redirect_uri = current_app.config["SPOTIFY_REDIRECT_URI"]
    authorization = connector_registry.get("spotify").build_authorization(
        client_id, redirect_uri
    )
    session["spotify_oauth"] = {
        "client_id": client_id,
        "code_verifier": authorization["code_verifier"],
        "state": authorization["state"],
        "redirect_uri": redirect_uri,
    }
    return redirect(authorization["url"])


@web_bp.get("/spotify/callback")
def spotify_callback():
    oauth = session.pop("spotify_oauth", {})
    if request.args.get("state") != oauth.get("state"):
        flash("Spotify OAuth state did not match. Please try again.")
        return redirect(url_for("web.connectors"))
    credentials = {
        "client_id": oauth["client_id"],
        "code": request.args["code"],
        "code_verifier": oauth["code_verifier"],
        "redirect_uri": oauth["redirect_uri"],
    }
    connected = connector_registry.get("spotify").connect(credentials)
    CredentialVault().save("spotify", connected)
    account = ConnectorAccount.query.filter_by(name="spotify").one()
    account.status = "configured"
    account.last_error = None
    db.session.commit()
    flash("Spotify connected.")
    return redirect(url_for("web.dashboard"))

