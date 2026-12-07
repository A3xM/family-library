#!/usr/bin/env python3
"""
Добавление книг в Notion из командной строки (для скилла /добавь-книги).

  python3 add_books_cli.py check books.json   # только чтение: дубли и следующий EXL No
  python3 add_books_cli.py add   books.json   # запись в Notion + обновление сайта

books.json - массив книг: title, author, publisher, genres, year, pages, isbn,
age, format, language, original_language, first_published, types, tags,
annotation, section, for_whom, to_buy. EXL No и дата внесения ставятся сами.
Вывод - JSON в stdout.
"""

import sys
import json
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from check_reading_list import (  # noqa: E402
    NOTION_DB_ID, NOTION_HEADERS, add_books_with_exl, get_max_exl_no, today_moscow,
)

SITE = "https://family-library-1k6h.onrender.com"


def find_duplicates(title: str) -> list[dict]:
    """Книги в базе, чьё название содержит начало искомого (только чтение)."""
    probe = title.strip()[:40]
    if not probe:
        return []
    r = requests.post(
        f"https://api.notion.com/v1/databases/{NOTION_DB_ID}/query",
        headers=NOTION_HEADERS,
        json={"page_size": 10,
              "filter": {"property": "Название", "title": {"contains": probe}}},
        timeout=15,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Notion API {r.status_code}: {r.text[:200]}")
    out = []
    for p in r.json().get("results", []):
        props = p["properties"]
        t = props["Название"]["title"]
        a = props.get("Имя автора", {}).get("rich_text", [])
        out.append({
            "title":  t[0]["plain_text"] if t else "",
            "author": a[0]["plain_text"] if a else "",
            "exl_no": props.get("EXL No", {}).get("number"),
            "url":    p.get("url"),
        })
    return out


def refresh_site() -> str:
    """Просит сайт перечитать библиотеку из Notion. Возвращает источник данных сайта."""
    try:
        r = requests.post(f"{SITE}/api/refresh", timeout=120)
        return r.json().get("source", f"HTTP {r.status_code}")
    except Exception as e:  # сайт мог заснуть - книги в Notion уже есть
        return f"не удалось: {e}"


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in ("check", "add"):
        print(__doc__)
        sys.exit(2)
    books = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    if isinstance(books, dict):
        books = [books]

    if sys.argv[1] == "check":
        report = {
            "next_exl_no": get_max_exl_no() + 1,
            "date_added":  today_moscow(),
            "books": [{"title": b.get("title"), "duplicates": find_duplicates(b.get("title") or "")}
                      for b in books],
        }
    else:
        results = add_books_with_exl(books)
        report = {"results": results, "site_source": refresh_site()}
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
