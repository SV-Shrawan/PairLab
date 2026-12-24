"""Compile guided examples from real offline checks. No account data is exported."""
import json
import shutil
import sqlite3
from pathlib import Path

from app import START
from reviews import check, comparison

cases = [
    ('Mutable default', 'collect.py', START,
     'def collect(item, items=None):\n    if items is None:\n        items = []\n    items.append(item)\n    return items\n'),
    ('Bare except', 'parse.py',
     'def parse(value):\n    try:\n        return int(value)\n    except:\n        return None\n',
     'def parse(value):\n    try:\n        return int(value)\n    except (ValueError, TypeError):\n        return None\n'),
    ('Missing colon', 'total.py', 'def total(prices)\n    return sum(prices)\n',
     'def total(prices):\n    return sum(prices)\n'),
]


def example(name, file, before, after):
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE jobs(id INTEGER PRIMARY KEY, room, rev, src, state, result)')
    jobs = []
    for rev, src in enumerate([before, after], 1):
        result = check(src)
        db.execute("INSERT INTO jobs VALUES(NULL,1,?,?,'done',?)", (rev, src, result))
        jobs.insert(0, dict(rev=rev, state='done', result=result))
    diff = comparison(db, 1)
    db.close()
    return dict(name=name, file=file, before=before, after=after, jobs=jobs, diff=diff)


if __name__ == '__main__':
    out = Path('dist')
    out.mkdir(exist_ok=True)
    for asset in ['style.css', 'studio.js']:
        shutil.copy(asset, out)
    html = Path('index.html').read_text().replace('<script defer', '<script src="samples.js"></script>\n<script defer')
    (out/'index.html').write_text(html)
    (out/'samples.js').write_text('window.samples = '+json.dumps([example(*case) for case in cases])+';')
