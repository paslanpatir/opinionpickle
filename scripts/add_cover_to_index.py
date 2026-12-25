from pathlib import Path
import re

CONTENT_DIR = Path("content")
COVER_PATTERNS = ["cover.jpg", "cover.jpeg", "cover.png", "cover.webp"]


def find_cover_file(folder: Path) -> str | None:
    for name in COVER_PATTERNS:
        p = folder / name
        if p.exists():
            return name
    return None


def detect_front_matter(text: str):
    """
    Returns:
        ("toml" or "yaml", front_matter_content, full_matched_block)
        or None
    """
    toml_match = re.match(r"^\+\+\+\s*\n(.*?)\n\+\+\+\s*\n?", text, flags=re.DOTALL)
    if toml_match:
        return "toml", toml_match.group(1), toml_match.group(0)

    yaml_match = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, flags=re.DOTALL)
    if yaml_match:
        return "yaml", yaml_match.group(1), yaml_match.group(0)

    return None


def extract_title(front_matter: str, fm_type: str) -> str:
    if fm_type == "toml":
        m = re.search(r'^title\s*=\s*"(.*)"\s*$', front_matter, flags=re.MULTILINE)
        if m:
            return m.group(1).strip()

    elif fm_type == "yaml":
        m = re.search(r'^title\s*:\s*["\']?(.*?)["\']?\s*$', front_matter, flags=re.MULTILINE)
        if m:
            return m.group(1).strip()

    return "Cover image"


def has_cover_block(front_matter: str, fm_type: str) -> bool:
    if fm_type == "toml":
        return re.search(r'^\[cover\]\s*$', front_matter, flags=re.MULTILINE) is not None

    if fm_type == "yaml":
        return re.search(r'^cover\s*:\s*$', front_matter, flags=re.MULTILINE) is not None

    return False


def build_cover_block(cover_file: str, title: str, fm_type: str) -> str:
    if fm_type == "toml":
        return (
            "\n[cover]\n"
            f'  image = "{cover_file}"\n'
            f'  alt = "{title}"\n'
            "  relative = true\n"
        )

    if fm_type == "yaml":
        return (
            "\ncover:\n"
            f'  image: "{cover_file}"\n'
            f'  alt: "{title}"\n'
            "  relative: true\n"
        )

    raise ValueError(f"Unsupported front matter type: {fm_type}")


def update_index(index_md: Path) -> None:
    text = index_md.read_text(encoding="utf-8")
    folder = index_md.parent

    cover_file = find_cover_file(folder)
    if not cover_file:
        return

    detected = detect_front_matter(text)
    if not detected:
        print(f"SKIP no front matter: {index_md}")
        return

    fm_type, front_matter, full_block = detected

    if has_cover_block(front_matter, fm_type):
        print(f"SKIP already has cover: {index_md}")
        return

    title = extract_title(front_matter, fm_type)
    cover_block = build_cover_block(cover_file, title, fm_type)

    if fm_type == "toml":
        new_full_block = f"+++\n{front_matter}{cover_block}\n+++\n"
    else:
        new_full_block = f"---\n{front_matter}{cover_block}\n---\n"

    new_text = text.replace(full_block, new_full_block, 1)
    index_md.write_text(new_text, encoding="utf-8")
    print(f"UPDATED {index_md}")


def main():
    for index_md in CONTENT_DIR.rglob("index.md"):
        update_index(index_md)


if __name__ == "__main__":
    main()