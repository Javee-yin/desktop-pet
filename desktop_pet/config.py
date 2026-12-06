"""配置与存档路径管理。

所有可写数据（配置、存档、日志）统一放在 %APPDATA%\\DesktopPet 下，
避免污染项目目录，也避免把宠物养到一半的数据弄丢。
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

APP_ID = "DesktopPet"
APP_NAME = "桌面宠物"

DEFAULT_CONFIG: dict = {
    "scale": 0.8,          # 用户缩放倍数（实际尺寸还会乘以系统 DPI 比例）
    "always_on_top": True,  # 是否始终置顶
    "auto_move": True,     # 是否允许自己在桌面上溜达
    "follow": False,       # 是否跟着鼠标跑
    "autostart": False,    # 开机自启
}


def _data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / APP_ID
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        path = Path.cwd()
    return path


DATA_DIR = _data_dir()
CONFIG_PATH = DATA_DIR / "config.json"
STATE_PATH = DATA_DIR / "state.json"
LOG_PATH = DATA_DIR / "pet.log"


def _read_json(path: Path) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, data: dict) -> None:
    """先写临时文件再替换，避免进程被强杀时留下半个坏文件。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(_read_json(CONFIG_PATH))
    return cfg


def save_config(cfg: dict) -> None:
    _write_json(CONFIG_PATH, {k: cfg.get(k, v) for k, v in DEFAULT_CONFIG.items()})


def load_state() -> dict:
    return _read_json(STATE_PATH)


def save_state(data: dict) -> None:
    _write_json(STATE_PATH, data)
