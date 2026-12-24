"""定位并校验 AutoUpdate 的本地配置。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


ENV_CONFIG = "MOD_AUTO_UPDATE_CONFIG"
DEFAULT_CONFIG = Path(".mod-auto-update") / "config.json"


class ConfigError(Exception):
    """配置文件缺失或内容不合法。"""


def _expand(text: str) -> str:
    return os.path.expandvars(os.path.expanduser(text))


def _require_text(data: dict, key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"字段 {key} 必须是非空字符串。")
    return value.strip()


def _config_path(explicit_path: str | None) -> Path:
    if explicit_path is not None:
        return Path(_expand(explicit_path)).expanduser().resolve()
    from_env = os.environ.get(ENV_CONFIG)
    if from_env and from_env.strip():
        return Path(_expand(from_env.strip())).resolve()
    return (Path.home() / DEFAULT_CONFIG).resolve()


@dataclass(frozen=True)
class Config:
    """一份已校验的本地配置。"""

    config_path: Path
    snapshot_root: Path
    game_dirs: tuple[Path, ...]
    ilspycmd: str
    installed_mod_dirs: tuple[Path, ...] = ()

    @classmethod
    def load(cls, explicit_path: str | None = None) -> "Config":
        config_path = _config_path(explicit_path)
        if not config_path.is_file():
            raise ConfigError(
                f"找不到配置文件：{config_path}\n"
                "请复制技能目录下的 config.example.json，填写本机路径后保存到该位置。"
            )
        try:
            raw = config_path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ConfigError(f"无法读取配置文件：{config_path}（{exc}）") from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ConfigError(f"配置文件不是合法 JSON：{config_path}（第 {exc.lineno} 行）") from exc
        if not isinstance(data, dict):
            raise ConfigError("配置文件的最外层必须是 JSON 对象。")

        root_text = _require_text(data, "snapshot_root")
        root = Path(_expand(root_text))
        if not root.is_absolute():
            root = config_path.parent / root
        root = root.resolve()
        if not root.is_dir():
            raise ConfigError(f"snapshot_root 指向的目录不存在：{root}")

        raw_game_dirs = data.get("game_dirs")
        if not isinstance(raw_game_dirs, list) or not all(
            isinstance(item, str) and item.strip() for item in raw_game_dirs
        ):
            raise ConfigError("字段 game_dirs 必须是字符串数组。")
        game_dirs: list[Path] = []
        for item in raw_game_dirs:
            candidate = Path(_expand(item))
            if not candidate.is_absolute():
                candidate = config_path.parent / candidate
            game_dirs.append(candidate.resolve())

        raw_installed_dirs = data.get("installed_mod_dirs", [])
        if not isinstance(raw_installed_dirs, list) or not all(
            isinstance(item, str) and item.strip() for item in raw_installed_dirs
        ):
            raise ConfigError("字段 installed_mod_dirs 必须是字符串数组。")
        installed_mod_dirs: list[Path] = []
        for item in raw_installed_dirs:
            candidate = Path(_expand(item))
            if not candidate.is_absolute():
                candidate = config_path.parent / candidate
            installed_mod_dirs.append(candidate.resolve())

        ilspy_text = _require_text(data, "ilspycmd")
        ilspy_expanded = _expand(ilspy_text)
        looks_like_path = "/" in ilspy_expanded or "\\" in ilspy_expanded
        if looks_like_path:
            ilspy_path = Path(ilspy_expanded)
            if not ilspy_path.is_absolute():
                ilspy_path = config_path.parent / ilspy_path
            ilspy_value = str(ilspy_path.resolve())
        else:
            ilspy_value = ilspy_expanded

        return cls(
            config_path=config_path,
            snapshot_root=root,
            game_dirs=tuple(game_dirs),
            ilspycmd=ilspy_value,
            installed_mod_dirs=tuple(installed_mod_dirs),
        )
