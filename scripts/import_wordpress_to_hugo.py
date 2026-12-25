#!/usr/bin/env python3
import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


NS = {
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "wp": "http://wordpress.org/export/1.2/",
}


def text(node: ET.Element | None, path: str, default: str = "") -> str:
    if node is None:
        return default
    child = node.find(path, NS)
    if child is None or child.text is None:
        return default
    return child.text.strip()


def sanitize_filename(value: str, fallback: str) -> str:
    base = value.strip().lower()
    if not base:
        base = fallback
    base = base.replace(" ", "-")
    base = re.sub(r"[^a-z0-9\-_]", "-", base)
    base = re.sub(r"-{2,}", "-", base).strip("-")
    return base or fallback


def toml_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def list_to_toml(values: list[str]) -> str:
    if not values:
        return "[]"
    return "[" + ", ".join(toml_string(v) for v in values) + "]"


def build_front_matter(
    title: str,
    date: str,
    author: str,
    slug: str,
    draft: bool,
    categories: list[str],
    tags: list[str],
) -> str:
    lines = ["+++"]
    lines.append(f"title = {toml_string(title or slug)}")
    if date:
        lines.append(f"date = {toml_string(date.replace(' ', 'T'))}")
    if slug:
        lines.append(f"slug = {toml_string(slug)}")
    if author:
        lines.append(f"author = {toml_string(author)}")
    lines.append(f"draft = {'true' if draft else 'false'}")
    if categories:
        lines.append(f"categories = {list_to_toml(categories)}")
    if tags:
        lines.append(f"tags = {list_to_toml(tags)}")
    lines.append("+++")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Import WordPress XML into Hugo Markdown.")
    parser.add_argument("xml_path", type=Path, help="Path to the WordPress XML export file")
    parser.add_argument("output_dir", type=Path, help="Hugo content output directory (e.g. content/posts)")
    args = parser.parse_args()

    xml_path = args.xml_path
    output_dir = args.output_dir

    if not xml_path.exists():
        print(f"XML file not found: {xml_path}", file=sys.stderr)
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)

    tree = ET.parse(xml_path)
    root = tree.getroot()
    channel = root.find("channel")
    if channel is None:
        print("Invalid export: missing <channel>", file=sys.stderr)
        return 1

    imported = 0
    skipped = 0
    used_names: set[str] = set()

    for item in channel.findall("item"):
        post_type = text(item, "wp:post_type")
        if post_type != "post":
            skipped += 1
            continue

        status = text(item, "wp:status")
        if status in {"auto-draft", "trash"}:
            skipped += 1
            continue

        post_id = text(item, "wp:post_id", default="0")
        slug = text(item, "wp:post_name")
        title = text(item, "title")
        date = text(item, "wp:post_date")
        author = text(item, "dc:creator")

        categories: list[str] = []
        tags: list[str] = []
        for cat in item.findall("category"):
            domain = cat.attrib.get("domain", "")
            name = (cat.text or "").strip()
            if not name:
                continue
            if domain == "category":
                categories.append(name)
            elif domain == "post_tag":
                tags.append(name)

        body = text(item, "content:encoded")
        body = html.unescape(body)

        fallback_name = f"post-{post_id}"
        filename_base = sanitize_filename(slug or title, fallback_name)
        filename = filename_base
        suffix = 2
        while filename in used_names or (output_dir / f"{filename}.md").exists():
            filename = f"{filename_base}-{suffix}"
            suffix += 1
        used_names.add(filename)

        front_matter = build_front_matter(
            title=title,
            date=date,
            author=author,
            slug=slug or filename,
            draft=(status != "publish"),
            categories=sorted(set(categories)),
            tags=sorted(set(tags)),
        )

        content = f"{front_matter}\n\n{body.strip()}\n"
        (output_dir / f"{filename}.md").write_text(content, encoding="utf-8")
        imported += 1

    print(f"Imported {imported} posts into {output_dir}")
    print(f"Skipped {skipped} non-post/ignored items")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
