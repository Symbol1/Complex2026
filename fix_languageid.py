#!/usr/bin/env python3
"""Keep the language metadata of the lecture notebooks stable in VS Code.

Two layers answer different questions (the reasons are in AGENTS.md):
- Every code cell gets metadata.vscode.languageId = "python", the syntax of its text.
  VS Code uses it for highlighting and Pylance, and to decide whether to run the cell.
  Without it, the cell falls back to language_info.name, which is "sage" in a Sage notebook.
- The notebook's metadata.language_info.name copies metadata.kernelspec.language:
  "sage" for SageMath notebooks, "python" for Python ones.
  When VS Code re-attaches the remembered kernel on opening a notebook,
  it writes that kernel.json "language" there, so the same value makes opening edit nothing.
  It also stops VS Code from dropping languageId on save,
  which it does whenever a cell's language equals language_info.name.
Running a cell makes VS Code copy the kernel's own report into language_info
(the Sage kernel reports "python"), so run this again before committing.
The kernelspec itself is left alone.
The same script is kept in Correct2026, Complex2026, and Differ2026.

Usage:
    python3 fix_languageid.py               # fix every .ipynb under this folder
    python3 fix_languageid.py 1104.ipynb    # fix the given notebooks
    python3 fix_languageid.py --check       # report only; exit 1 if anything needs fixing
"""
import json
import sys
from pathlib import Path


def fix(nb):
    """Return a list of the changes needed; apply them to nb in place."""
    changes = []
    for index, cell in enumerate(nb['cells']):
        if cell['cell_type'] != 'code':
            continue
        vscode = cell.setdefault('metadata', {}).setdefault('vscode', {})
        if vscode.get('languageId') != 'python':
            changes.append(f"cell {index} ({cell.get('id', '?')}): languageId {vscode.get('languageId')!r} -> 'python'")
            vscode['languageId'] = 'python'
    metadata = nb.setdefault('metadata', {})
    target = metadata.get('kernelspec', {}).get('language') or 'python'
    language_info = metadata.setdefault('language_info', {})
    if language_info.get('name') != target:
        changes.append(f"language_info.name {language_info.get('name')!r} -> {target!r}")
        language_info['name'] = target
    return changes


def main(args):
    check = '--check' in args
    paths = [Path(a) for a in args if a != '--check']
    if not paths:
        here = Path(__file__).resolve().parent
        paths = sorted(p for p in here.rglob('*.ipynb') if '.ipynb_checkpoints' not in p.parts)
    needs_fix = False
    for path in paths:
        nb = json.loads(path.read_text(encoding='utf-8'))
        changes = fix(nb)
        if not changes:
            continue
        needs_fix = True
        print(f"{path}: {len(changes)} change{'s' if len(changes) > 1 else ''}{' needed' if check else ''}")
        for change in changes:
            print('  ' + change)
        if not check:
            # same layout as Jupyter and VS Code: one-space indent, UTF-8, trailing newline
            path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if not needs_fix:
        print('Nothing to fix: every code cell has languageId "python", '
              'and language_info.name matches kernelspec.language.')
    return 1 if check and needs_fix else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
