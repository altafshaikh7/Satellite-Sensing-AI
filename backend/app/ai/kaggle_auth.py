"""Credential presence only; never read, return or log secret values."""
import os
from pathlib import Path

def credential_available():
    home=Path.home()/'.kaggle'
    legacy=Path(os.environ.get('KAGGLE_CONFIG_DIR',str(home)))/'kaggle.json'
    return bool(os.environ.get('KAGGLE_API_TOKEN') or os.environ.get('KAGGLE_API_V1_TOKEN') or (os.environ.get('KAGGLE_USERNAME') and os.environ.get('KAGGLE_KEY')) or legacy.is_file() or any((home/name).is_file() for name in ('access_token','access_token.txt','credentials.json')))
