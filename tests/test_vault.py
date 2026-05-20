from alchemy import create_app
from alchemy.config import TestConfig
from alchemy.models import EncryptedCredential
from alchemy.security import CredentialVault


def test_vault_encrypts_stored_credentials():
    app = create_app(TestConfig)
    with app.app_context():
        vault = CredentialVault()
        vault.save("spotify", {"access_token": "plain-secret"})

        row = EncryptedCredential.query.filter_by(connector_name="spotify").one()
        assert b"plain-secret" not in row.encrypted_payload
        assert vault.load("spotify")["access_token"] == "plain-secret"

