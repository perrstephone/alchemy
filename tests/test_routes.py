from io import BytesIO

from alchemy import create_app
from alchemy.config import TestConfig
from alchemy.models import Activity, ConnectorAccount


def test_dashboard_renders_without_credentials():
    app = create_app(TestConfig)
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert b"Personal Analytics" in response.data
    with app.app_context():
        assert ConnectorAccount.query.count() == 3


def test_import_upload_creates_activity():
    app = create_app(TestConfig)
    client = app.test_client()

    response = client.post(
        "/connectors/goodreads/import",
        data={
            "import_file": (
                BytesIO(b"title,rating,date\nThe Book,5,2026-05-20T10:00:00Z\n"),
                "books.csv",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    with app.app_context():
        assert Activity.query.count() == 1
