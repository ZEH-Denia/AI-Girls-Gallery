"""Rebuild the offline gallery and the GitHub directory with Python 3.9+."""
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
    print(len(items), 'images,', len(counts), 'characters,', len(set(r['source'] for r in items)), 'posts')


if __name__ == '__main__':
    build()
