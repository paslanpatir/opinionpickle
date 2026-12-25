#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
WordPress XML export -> Hugo Markdown converter

Ne yapar:
- WordPress export XML dosyasını okur
- post/page içeriklerini ayıklar
- HTML içeriği Markdown'a çevirir
- Hugo uyumlu index.md dosyaları üretir
- URL yapısını korumak için front matter içine `url` ekler

Senin URL örneğine göre hedef yapı:
https://opinionpickle.com/asklar-ve-dertler/sarnic/

=> output:
content/asklar-ve-dertler/sarnic/index.md

Kullanım:
    python wp_to_hugo.py --xml wordpress-export.xml --output ./site_content

Opsiyonel:
    python wp_to_hugo.py --xml wordpress-export.xml --output ./site_content --site-url https://opinionpickle.com
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

try:
    from markdownify import markdownify as html_to_markdown
except ImportError:
    print(
        "Bu script 'markdownify' paketine ihtiyaç duyar.\n"
        "Kurmak için:\n"
        "pip install markdownify",
        file=sys.stderr,
    )
    raise


NS = {
    "content": "http://purl.org/rss/1.0/modules/content/",
    "wp": "http://wordpress.org/export/1.2/",
    "dc": "http://purl.org/dc/elements/1.1/",
}


@dataclass
class WPItem:
    title: str
    slug: str
    post_type: str
    status: str
    creator: Optional[str]
    pub_date: Optional[str]
    post_date: Optional[str]
    excerpt: Optional[str]
    content_html: str
    categories: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


def sanitize_slug(value: str) -> str:
    """
    Güvenli klasör/dosya adı üretir.
    WordPress slug varsa çoğu durumda zaten temizdir.
    """
    value = value.strip().lower()
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^\w\s-]", "", value)
    value = re.sub(r"[-\s]+", "-", value).strip("-")
    return value or "untitled"


def safe_text(elem: Optional[ET.Element]) -> str:
    return elem.text.strip() if elem is not None and elem.text else ""


def parse_wp_date(date_str: Optional[str]) -> Optional[str]:
    """
    WordPress tarihini Hugo front matter için ISO benzeri formata çevirir.
    Örn:
    '2024-04-15 10:23:11' -> '2024-04-15T10:23:11'
    """
    if not date_str:
        return None
    date_str = date_str.strip()
    if not date_str or date_str.startswith("0000-00-00"):
        return None

    for fmt in ("%Y-%m-%d %H:%M:%S", "%a, %d %b %Y %H:%M:%S %z"):
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.isoformat()
        except ValueError:
            continue

    return None


def html_body_to_markdown(html_content: str) -> str:
    """
    HTML -> Markdown dönüşümü.
    Birkaç küçük temizlik de yapar.
    """
    html_content = html.unescape(html_content or "").strip()

    markdown = html_to_markdown(
        html_content,
        heading_style="ATX",
        bullets="-",
        strong_em_symbol="**",
    )

    # Gereksiz fazla boş satırları toparla
    markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip()
    return markdown


def parse_items(xml_path: Path) -> List[WPItem]:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    channel = root.find("channel")
    if channel is None:
        raise ValueError("Geçerli bir WordPress export XML dosyası görünmüyor.")

    items: List[WPItem] = []

    for item in channel.findall("item"):
        title = safe_text(item.find("title"))
        creator = safe_text(item.find("dc:creator", NS)) or None
        pub_date = safe_text(item.find("pubDate")) or None
        post_date = safe_text(item.find("wp:post_date", NS)) or None
        slug = safe_text(item.find("wp:post_name", NS))
        post_type = safe_text(item.find("wp:post_type", NS))
        status = safe_text(item.find("wp:status", NS))
        excerpt = safe_text(item.find("excerpt:encoded")) if item.find("excerpt:encoded") is not None else None

        content_elem = item.find("content:encoded", NS)
        content_html = content_elem.text if content_elem is not None and content_elem.text else ""

        if post_type not in {"post", "page"}:
            continue

        if status not in {"publish", "draft", "future", "private"}:
            continue

        categories: List[str] = []
        tags: List[str] = []

        for cat in item.findall("category"):
            domain = cat.attrib.get("domain", "")
            nicename = cat.attrib.get("nicename", "")
            label = (cat.text or "").strip()

            if domain == "category":
                categories.append(nicename or sanitize_slug(label))
            elif domain == "post_tag":
                tags.append(label)

        if not slug:
            slug = sanitize_slug(title)

        items.append(
            WPItem(
                title=title or slug,
                slug=slug,
                post_type=post_type,
                status=status,
                creator=creator,
                pub_date=pub_date,
                post_date=post_date,
                excerpt=excerpt,
                content_html=content_html,
                categories=dedupe_preserve_order(categories),
                tags=dedupe_preserve_order(tags),
            )
        )

    return items


def dedupe_preserve_order(values: List[str]) -> List[str]:
    seen = set()
    out = []
    for v in values:
        if v not in seen:
            seen.add(v)
            out.append(v)
    return out


def choose_primary_category(item: WPItem) -> str:
    """
    Senin URL yapında kategori kullanıldığı için birincil kategori seçiyoruz.
    Kategori yoksa fallback:
    - post => posts
    - page => pages
    """
    if item.categories:
        return item.categories[0]
    return "pages" if item.post_type == "page" else "posts"


def build_url(item: WPItem) -> str:
    """
    WordPress URL yapına uygun kalıcı path.
    Örn:
    /asklar-ve-dertler/sarnic/
    """
    primary_category = choose_primary_category(item)
    return f"/{primary_category}/{item.slug}/"


def build_output_path(base_output: Path, item: WPItem) -> Path:
    """
    Hugo leaf bundle yapısı:
    content/<kategori>/<slug>/index.md
    """
    primary_category = choose_primary_category(item)
    return base_output / primary_category / item.slug / "index.md"


def yaml_list(values: List[str]) -> str:
    if not values:
        return "[]"
    escaped = [f'"{v.replace(chr(34), r"\"")}"' for v in values]
    return "[" + ", ".join(escaped) + "]"


def build_front_matter(item: WPItem, site_url: Optional[str] = None) -> str:
    date_value = parse_wp_date(item.post_date) or parse_wp_date(item.pub_date)

    url_path = build_url(item)

    lines = ["---"]
    lines.append(f'title: "{escape_yaml_string(item.title)}"')
    lines.append(f'slug: "{escape_yaml_string(item.slug)}"')
    lines.append(f'url: "{url_path}"')

    if date_value:
        lines.append(f'date: "{date_value}"')

    if item.excerpt:
        lines.append(f'description: "{escape_yaml_string(clean_inline_text(item.excerpt))}"')

    if item.creator:
        lines.append(f'author: "{escape_yaml_string(item.creator)}"')

    lines.append(f"draft: {'true' if item.status != 'publish' else 'false'}")
    lines.append(f"categories: {yaml_list(item.categories)}")
    lines.append(f"tags: {yaml_list(item.tags)}")

    if site_url:
        canonical = site_url.rstrip("/") + url_path
        lines.append(f'canonicalURL: "{canonical}"')

    lines.append("---")
    return "\n".join(lines)


def clean_inline_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def escape_yaml_string(value: str) -> str:
    return (value or "").replace("\\", "\\\\").replace('"', '\\"')


def write_item(base_output: Path, item: WPItem, site_url: Optional[str] = None) -> Path:
    md_body = html_body_to_markdown(item.content_html)
    front_matter = build_front_matter(item, site_url=site_url)

    output_path = build_output_path(base_output, item)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    content = f"{front_matter}\n\n{md_body}\n"
    output_path.write_text(content, encoding="utf-8")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert WordPress XML export to Hugo Markdown.")
    parser.add_argument("--xml", required=True, help="WordPress export XML dosya yolu")
    parser.add_argument("--output", required=True, help="Çıktı klasörü (ör. ./content)")
    parser.add_argument(
        "--site-url",
        required=False,
        default=None,
        help="Opsiyonel site URL'i (ör. https://opinionpickle.com)",
    )
    args = parser.parse_args()

    xml_path = Path(args.xml)
    output_dir = Path(args.output)

    if not xml_path.exists():
        raise FileNotFoundError(f"XML dosyası bulunamadı: {xml_path}")

    items = parse_items(xml_path)
    if not items:
        print("Dönüştürülecek post/page bulunamadı.")
        return

    written = []
    for item in items:
        path = write_item(output_dir, item, site_url=args.site_url)
        written.append(path)

    print(f"{len(written)} adet içerik yazıldı.")
    print("İlk birkaç dosya:")
    for p in written[:10]:
        print(f" - {p}")


if __name__ == "__main__":
    main()