"""Rebuild the offline gallery, catalog, and README stats with Python 3.9+."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent
CST = timezone(timedelta(hours=8))


def validate(items):
    seen = set()
    for row in items:
        if set(row) != {'id', 'title', 'author', 'source', 'published', 'characters'}:
            raise ValueError("Unexpected columns")
        key = row['id']
        if key in seen or not re.fullmatch(r'3_\d+', key):
            raise ValueError(f"Duplicate or invalid ID {key}")
        seen.add(key)
        if (not re.fullmatch(r'@[a-zA-Z0-9_]{1,15}', row['author'])
                or not re.fullmatch(r'https://x\.com/' + row['author'][1:] + r'/status/\d+', row['source'])):
            raise ValueError(f"Check source for {key}")
        datetime.strptime(row['published'], '%Y-%m-%dT%H:%M:%SZ')
        tags = row['characters']
        if not isinstance(tags, list) or not tags or len(set(tags)) != len(tags):
            raise ValueError(f"Check characters for {key}")
        if any(not re.fullmatch(r'[\w 、，·（）/&＋+×-]+', s) for s in [row['title'], *tags]):
            raise ValueError(f"Invalid text for {key}")


def sync_readme(items, n_chars):
    dates = [
        datetime.strptime(row['published'], '%Y-%m-%dT%H:%M:%S%z').astimezone(CST).date()
        for row in items
    ]
    day = max([datetime.now(CST).date(), *dates])
    n_records = len(items)
    n_authors = len({row['author'] for row in items})
    n_posts = len({row['source'] for row in items})
    line = (
        f'截至 {day.year} 年 {day.month} 月 {day.day} 日，收录 **{n_records} 条记录**，'
        f'涵盖 {n_chars} 个角色标签、{n_authors} 个发布账号和 {n_posts} 条 X 原帖。'
    )
    path = ROOT / 'README.md'
    text = path.read_text(encoding='utf-8')
    updated, found = re.subn(r'^截至 .*$', line, text, count=1, flags=re.M)
    if found != 1:
        raise ValueError('README stats line not found')
    path.write_text(updated, encoding='utf-8')
    return n_records, n_authors, n_posts


def build():
    items = json.loads((ROOT / 'data/gallery.json').read_text(encoding='utf-8'))
    validate(items)
    items.sort(key=lambda d: d['published'], reverse=True)
    counts = Counter(tag for r in items for tag in r['characters'])
    toc = ['# AI娘涩图库 · 角色目录', '',
           '含成人向插画链接。多角色作品会出现在各自的目录中，同一原帖可能收录多张。日期按北京时间显示。', '']
    toc += ['　'.join(f'[{tag} ({n})](#{tag.lower()})' for tag, n in counts.most_common()), '']
    for tag, _ in counts.most_common():
        toc.extend([f'## {tag}', '', '| 作品 | 发布账号 | 发布日期 | 媒体编号 |',
                    '| --- | --- | --- | --- |'])
        for row in items:
            if tag in row['characters']:
                day = datetime.strptime(row['published'], '%Y-%m-%dT%H:%M:%S%z').astimezone(CST).date()
                toc.append('| [{title}]({source}) | `{author}` | '.format(**row) + f"{day} | `{row['id']}` |")
        toc.extend(['', '[返回目录](#ai娘涩图库--角色目录)', ''])
    (ROOT / 'CATALOG.md').write_text('\n'.join(toc), encoding='utf-8')
    template = (ROOT / 'viewer.html').read_text(encoding='utf-8')
    payload = json.dumps(items, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    html = template.replace('/*DATA*/[]', payload)
    (ROOT / 'index.html').write_text(html, encoding='utf-8')
    n_records, n_authors, n_posts = sync_readme(items, len(counts))
    print(n_records, 'records,', len(counts), 'characters,', n_authors, 'authors,', n_posts, 'posts')


if __name__ == '__main__':
    build()
