from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Dict, Any

from PIL import Image, ImageOps

CONTENT_DIR = Path("content")
BACKUP_ROOT = Path(".original_images")

MAX_COVER_WIDTH = 800
MAX_IMAGE_WIDTH = 600

JPEG_QUALITY = 85
WEBP_QUALITY = 85
PNG_COMPRESS_LEVEL = 9

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
COVER_NAMES = {"cover.jpg", "cover.jpeg", "cover.png", "cover.webp"}
STATE_FILE_NAME = ".optimized.json"

SETTINGS_SIGNATURE = (
    f"cover={MAX_COVER_WIDTH};"
    f"image={MAX_IMAGE_WIDTH};"
    f"jpeg={JPEG_QUALITY};"
    f"webp={WEBP_QUALITY};"
    f"png={PNG_COMPRESS_LEVEL}"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_state(folder: Path) -> Dict[str, Any]:
    state_path = folder / STATE_FILE_NAME
    if not state_path.exists():
        return {}
    try:
        return json.loads(state_path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(folder: Path, state: Dict[str, Any]) -> None:
    state_path = folder / STATE_FILE_NAME
    state_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def is_cover_image(path: Path) -> bool:
    return path.name.lower() in COVER_NAMES


def target_width_for(path: Path) -> int:
    return MAX_COVER_WIDTH if is_cover_image(path) else MAX_IMAGE_WIDTH


def get_backup_path(path: Path) -> Path:
    rel = path.relative_to(CONTENT_DIR)
    return BACKUP_ROOT / rel


def ensure_original_backup(path: Path) -> Path:
    backup_path = get_backup_path(path)
    if not backup_path.exists():
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup_path)
    return backup_path


def should_process(path: Path, state: Dict[str, Any]) -> bool:
    key = path.name
    entry = state.get(key)

    if not entry:
        return True

    if entry.get("settings_signature") != SETTINGS_SIGNATURE:
        return True

    current_hash = sha256_file(path)
    if entry.get("hash") != current_hash:
        return True

    if entry.get("status") != "optimized":
        return True

    return False


def resize_from_source_to_target(source_path: Path, target_path: Path, max_width: int) -> dict:
    with Image.open(source_path) as img:
        img = ImageOps.exif_transpose(img)
        original_width, original_height = img.size

        if original_width <= max_width:
            if source_path.resolve() != target_path.resolve():
                shutil.copy2(source_path, target_path)

            return {
                "changed": False,
                "reason": "already_small_enough",
                "source_width": original_width,
                "source_height": original_height,
                "width": original_width,
                "height": original_height,
            }

        new_height = int(original_height * (max_width / original_width))
        resized = img.resize((max_width, new_height), Image.LANCZOS)

        ext = target_path.suffix.lower()
        save_kwargs = {}

        if ext in {".jpg", ".jpeg"}:
            if resized.mode not in ("RGB", "L"):
                resized = resized.convert("RGB")
            save_kwargs = {
                "quality": JPEG_QUALITY,
                "optimize": True,
                "progressive": True,
            }
        elif ext == ".png":
            save_kwargs = {
                "optimize": True,
                "compress_level": PNG_COMPRESS_LEVEL,
            }
        elif ext == ".webp":
            save_kwargs = {
                "quality": WEBP_QUALITY,
                "method": 6,
            }

        resized.save(target_path, **save_kwargs)

        return {
            "changed": True,
            "reason": "resized",
            "source_width": original_width,
            "source_height": original_height,
            "width": max_width,
            "height": new_height,
        }


def process_folder(folder: Path) -> None:
    state = load_state(folder)
    updated = False

    for path in folder.iterdir():
        if not path.is_file():
            continue
        if path.name == STATE_FILE_NAME:
            continue
        if path.suffix.lower() not in SUPPORTED_EXTS:
            continue

        if not should_process(path, state):
            print(f"SKIP already optimized: {path}")
            continue

        backup_path = ensure_original_backup(path)
        max_width = target_width_for(path)

        # Yeniden üretimde her zaman orijinal yedek tercih edilir
        source_path = backup_path if backup_path.exists() else path

        result = resize_from_source_to_target(
            source_path=source_path,
            target_path=path,
            max_width=max_width,
        )
        new_hash = sha256_file(path)
        backup_hash = sha256_file(backup_path) if backup_path.exists() else None

        state[path.name] = {
            "hash": new_hash,
            "backup_hash": backup_hash,
            "status": "optimized",
            "settings_signature": SETTINGS_SIGNATURE,
            "is_cover": is_cover_image(path),
            "max_width": max_width,
            "backup_path": str(backup_path),
            **result,
        }
        updated = True

        if result["changed"]:
            print(
                f"UPDATED {path} | "
                f'{result["source_width"]}x{result["source_height"]} -> '
                f'{result["width"]}x{result["height"]} '
                f"(from original backup)"
            )
        else:
            print(
                f"SKIP small enough: {path} | "
                f'{result["width"]}x{result["height"]} '
                f"(restored/copied from original if needed)"
            )

    if updated:
        save_state(folder, state)


def main() -> None:
    for folder in CONTENT_DIR.rglob("*"):
        if folder.is_dir():
            process_folder(folder)


if __name__ == "__main__":
    main()