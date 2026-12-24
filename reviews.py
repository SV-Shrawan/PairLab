import ast
from difflib import SequenceMatcher


def check(src):
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return f"Line {e.lineno}: {e.msg}"
    notes = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in n.args.defaults + n.args.kw_defaults:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                    notes.append(f"Line {d.lineno}: Mutable default persists between calls. Use None and initialize inside the function.")
        if isinstance(n, ast.ExceptHandler) and n.type is None:
            notes.append(f"Line {n.lineno}: Catch a specific exception.")
    return "\n".join(notes) or "No syntax, mutable literal default or bare except issues found."

def comparison(c, room):
    # A repeated review of the same version should not hide the previous one.
    snapshots = c.execute("""
        SELECT rev, src, result FROM jobs WHERE id IN (
            SELECT MAX(id) FROM jobs WHERE room=? AND state='done'
            GROUP BY rev ORDER BY rev DESC LIMIT 2
        ) ORDER BY rev
    """, (room,)).fetchall()
    if len(snapshots) < 2:
        return {"versions": []}
    versions = [dict(rev=v, result=result) for v, _, result in snapshots]
    before, after = [src.split("\n") for _, src, _ in snapshots]
    # Keep line matching bounded on long, repetitive documents.
    if max(len(before), len(after)) > 1500:
        return dict(versions=versions, rows=None)
    rows = []
    for op, i, end_i, j, end_j in SequenceMatcher(None, before, after).get_opcodes():
        for offset in range(max(end_i-i, end_j-j)):
            left, right = i+offset, j+offset
            rows.append([op, left+1 if left < end_i else None,
                         before[left] if left < end_i else "",
                         right+1 if right < end_j else None,
                         after[right] if right < end_j else ""])
    return dict(versions=versions, rows=rows)
