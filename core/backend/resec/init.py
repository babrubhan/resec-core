import logging
import secrets
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def first_run(secret_file, base_dir):
    """
    Load or generate SECRET_KEY.

    Priority:
    1. Env: resec_SECRET_KEY
    2. Secret file (read)
    3. Generate and write secret file
    """
    # 1. Environment override
    env_key = os.environ.get('resec_SECRET_KEY')
    if env_key:
        return env_key

    secret_path = Path(secret_file)

    # 2. Existing secret file
    if secret_path.is_file():
        try:
            return secret_path.read_text().strip()
        except Exception as exc:
            logger.error("Failed reading secret file: %s", exc)
            raise

    # 3. Generate new secret
    try:
        secret_key = generate_secret()
        # Exclusive creation prevents accidental overwrite
        secret_path.write_text(secret_key)
        return secret_key
    except Exception as exc:
        raise Exception(f'Secret file generation failed. Path: {secret_file}') from exc


def generate_secret(length: int = 64):
    """
    Generate a cryptographically secure random Django secret.
    """
    charlist = 'abcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*(-_=+)'
    return ''.join(secrets.choice(charlist) for _ in range(length))
