"""봇 config 영속 — Fernet 암호화.

키는 bot 파일과 다른 파일에 분리 저장(평문 노출 최소화). 둘 다 레포 밖
홈 디렉토리(기본 ~/.claude-tag-poc)에 두어 커밋 유입을 원천 차단.
"""

import json
import os
from pathlib import Path

from cryptography.fernet import Fernet


def _data_dir() -> Path:
    return Path(os.getenv("CTP_DATA_DIR", str(Path.home() / ".claude-tag-poc")))


def _key_file() -> Path:
    return _data_dir() / "secret.key"


def _bot_file() -> Path:
    return _data_dir() / "bot.json.enc"


def _fernet() -> Fernet:
    d = _data_dir()
    d.mkdir(parents=True, exist_ok=True)
    kf = _key_file()
    if not kf.exists():
        kf.write_bytes(Fernet.generate_key())
        kf.chmod(0o600)
    return Fernet(kf.read_bytes())


def save_bot(cfg: dict) -> None:
    token = _fernet().encrypt(json.dumps(cfg).encode())
    bf = _bot_file()
    bf.write_bytes(token)
    bf.chmod(0o600)


def load_bot() -> dict | None:
    bf = _bot_file()
    if not bf.exists():
        return None
    return json.loads(_fernet().decrypt(bf.read_bytes()))


def clear_bot() -> None:
    _bot_file().unlink(missing_ok=True)
