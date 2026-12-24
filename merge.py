"""Conservative three-way merge for independent line edits."""
from difflib import SequenceMatcher


def merge(base, local, remote):
    if local == remote or remote == base:
        return local
    if local == base:
        return remote
    lines = base.splitlines(keepends=True)
    if max(len(lines), local.count("\n"), remote.count("\n")) > 1500:
        return None

    def edits(text):
        target = text.splitlines(keepends=True)
        matcher = SequenceMatcher(None, lines, target, autojunk=False)
        return [(i, j, target[a:b]) for op, i, j, a, b in matcher.get_opcodes()
                if op != "equal"]

    changes = edits(remote)
    incoming = edits(local)
    for a, b, replacement in incoming:
        for i, j, other in changes:
            if (a, b, replacement) == (i, j, other):
                continue
            if a == i or max(a, i) < min(b, j):
                return None
    for start, end, new in sorted(changes + [e for e in incoming if e not in changes],
                                  reverse=True):
        lines[start:end] = new
    return "".join(lines)
