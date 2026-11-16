"""Credential presence only; never read, return or log secret values."""
import os
from pathlib import Path


def credential_available(config_dir=None):
    explicit = config_dir if config_dir is not None else os.environ.get('KAGGLE_CONFIG_DIR')
    roots = []
    if explicit:
        roots.extend([Path(explicit), Path(explicit) / '.kaggle'])
    else:
        roots.append(Path.home() / '.kaggle')

    for root in roots:
        if (
            os.environ.get('KAGGLE_API_TOKEN')
            or os.environ.get('KAGGLE_API_V1_TOKEN')
            or (os.environ.get('KAGGLE_USERNAME') and os.environ.get('KAGGLE_KEY'))
            or (root / 'kaggle.json').is_file()
            or any((root / name).is_file() for name in ('access_token', 'access_token.txt', 'credentials.json'))
        ):
            return True
    return False
