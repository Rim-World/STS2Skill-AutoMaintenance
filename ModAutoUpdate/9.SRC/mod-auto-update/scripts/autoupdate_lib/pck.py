"""读取 Godot PCK，并提取参考快照需要的本地化资料。"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import BinaryIO


class PckError(Exception):
    """PCK 无法解析或提取结果不符合预期。"""


@dataclass(frozen=True)
class PckEntry:
    path: str
    offset: int
    size: int


@dataclass(frozen=True)
class PckArchive:
    file_base: int
    file_size: int
    entries: tuple[PckEntry, ...]


@dataclass(frozen=True)
class ExtractionResult:
    pck_entries: int
    localization_files: int
    localization_languages: int
    card_index_keys: int


def _read_exact(stream: BinaryIO, count: int) -> bytes:
    value = stream.read(count)
    if len(value) != count:
        raise PckError(f"PCK 文件提前结束：还需要 {count} 字节，只读到 {len(value)} 字节。")
    return value


def read_pck_index(pck_path: Path) -> PckArchive:
    """只读取 PCK 头与目录，不写出任何文件。"""

    try:
        file_size = pck_path.stat().st_size
        with pck_path.open("rb") as stream:
            if _read_exact(stream, 4) != b"GDPC":
                raise PckError("不是 Godot PCK：文件头不是 GDPC。")
            pack_version = struct.unpack("<I", _read_exact(stream, 4))[0]
            if pack_version != 3:
                raise PckError(f"不支持的 PCK 格式版本：{pack_version}（当前只支持 3）。")
            _read_exact(stream, 12)  # major / minor / patch
            _read_exact(stream, 4)  # flags
            file_base, dir_offset = struct.unpack("<QQ", _read_exact(stream, 16))
            if file_base > file_size or dir_offset + 4 > file_size:
                raise PckError("PCK 头部中的偏移超出文件范围。")
            stream.seek(dir_offset)
            entry_count = struct.unpack("<I", _read_exact(stream, 4))[0]
            if entry_count > 5_000_000:
                raise PckError(f"PCK 条目数异常：{entry_count}。")
            entries: list[PckEntry] = []
            for _ in range(entry_count):
                path_len = struct.unpack("<I", _read_exact(stream, 4))[0]
                if path_len == 0 or path_len > 1_000_000:
                    raise PckError(f"PCK 条目路径长度异常：{path_len}。")
                raw_path = _read_exact(stream, path_len).split(b"\x00", 1)[0]
                try:
                    path = raw_path.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise PckError("PCK 条目路径不是合法的 UTF-8。") from exc
                offset, size = struct.unpack("<QQ", _read_exact(stream, 16))
                _read_exact(stream, 20)  # MD5 与 flags
                if not path:
                    raise PckError("PCK 条目路径为空。")
                if file_base + offset + size > file_size:
                    raise PckError(f"PCK 条目超出文件范围：{path}")
                entries.append(PckEntry(path=path, offset=offset, size=size))
    except OSError as exc:
        raise PckError(f"无法读取 PCK：{pck_path}（{exc}）") from exc
    return PckArchive(file_base=file_base, file_size=file_size, entries=tuple(entries))


def _write_card_index(out_dir: Path) -> int:
    index: dict[str, dict[str, dict[str, object]]] = {}
    for language in ("eng", "zhs"):
        cards_path = out_dir / "localization" / language / "cards.json"
        if not cards_path.is_file():
            continue
        try:
            table = json.loads(cards_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(table, dict):
            continue
        for key, value in table.items():
            if not isinstance(key, str):
                continue
            if not (key.endswith(".description") or key.endswith(".title")):
                continue
            card = key.split(".", 1)[0]
            field = "title" if key.endswith(".title") else "description"
            slot = index.setdefault(card, {"title": {}, "description": {}})
            slot[field][language] = value
    target = out_dir / "card-index-eng-zhs.json"
    target.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(index)


def extract_reference_files(pck_path: Path, out_dir: Path) -> ExtractionResult:
    """提取全部 localization/ 条目，同时写出全量文件清单和卡牌索引。"""

    archive = read_pck_index(pck_path)
    localization_root = (out_dir / "localization").resolve()
    localized_files = 0
    language_dirs: set[str] = set()
    try:
        with pck_path.open("rb") as stream:
            for entry in archive.entries:
                if not entry.path.startswith("localization/"):
                    continue
                parts = PurePosixPath(entry.path).parts
                if (
                    len(parts) < 2
                    or parts[0] != "localization"
                    or any(part in ("", ".", "..") for part in parts)
                ):
                    raise PckError(f"PCK 中的本地化路径不安全：{entry.path!r}")
                destination = out_dir.joinpath(*parts)
                if not destination.resolve().is_relative_to(localization_root):
                    raise PckError(f"PCK 中的本地化路径越出输出目录：{entry.path!r}")
                stream.seek(archive.file_base + entry.offset)
                payload = stream.read(entry.size)
                if len(payload) != entry.size:
                    raise PckError(f"读取 PCK 条目失败：{entry.path}")
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(payload)
                localized_files += 1
                if len(parts) >= 3:
                    language_dirs.add(parts[1])
    except OSError as exc:
        raise PckError(f"读取 PCK 条目失败：{pck_path}（{exc}）") from exc

    if localized_files == 0:
        raise PckError("PCK 中没有 localization/ 资料。")

    list_path = out_dir / "filelist.txt"
    with list_path.open("w", encoding="utf-8", newline="\n") as list_file:
        for entry in sorted(archive.entries, key=lambda item: item.path):
            list_file.write(f"{entry.path}\t{entry.size}\n")

    card_index_keys = _write_card_index(out_dir)
    return ExtractionResult(
        pck_entries=len(archive.entries),
        localization_files=localized_files,
        localization_languages=len(language_dirs),
        card_index_keys=card_index_keys,
    )
