"""Preview/import personally written tests; never changes human validation fields."""
import argparse
import ast
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'plan/contributions/hassan'
IDS = tuple(f'T{i}' for i in range(11, 16))


def prepare(tasks_path, folder, ids):
    rows = [json.loads(s) for s in tasks_path.read_text().splitlines() if s.strip()]
    selected = set(ids)
    if not selected or not selected <= set(IDS):
        raise ValueError('Identifiants T11–T15 requis')
    if len({r['id'] for r in rows}) != len(rows) or not selected <= {r['id'] for r in rows}:
        raise ValueError('Identifiants manquants ou dupliqués dans les tâches')
    for row in rows:
        if row['id'] not in selected:
            continue
        code = (folder / (row['id'] + '.py')).read_text()
        tree = ast.parse(code)
        if 'A_COMPLETER' in code or any(isinstance(n, ast.Constant) and n.value is Ellipsis for n in ast.walk(tree)):
            raise ValueError(row['id'] + ' : squelette encore incomplet')
        if not any(isinstance(n, ast.Assert) for n in ast.walk(tree)):
            raise ValueError(row['id'] + ' : aucune assertion trouvée')
        row['tests'] = code
    return rows


def integrate(tasks_path, folder, ids, apply=False, backup_dir=None):
    original = tasks_path.read_bytes()
    rows = prepare(tasks_path, folder, ids)
    before = {r['id']: r for r in map(json.loads, original.decode().splitlines())}
    changed = [r['id'] for r in rows if r['tests'] != before[r['id']]['tests']]
    report = {'mode': 'application' if apply else 'apercu', 'changed': changed,
              'human_validation_changed': False}
    if apply and changed:
        # Preserve the preceding tests for correction/recovery, including nonempty tests.
        backup_dir = backup_dir or ROOT / '.cache/sauvegardes-tests'
        backup_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=backup_dir, prefix='taches-', suffix='.jsonl', delete=False) as backup:
            backup.write(original)
            report['backup'] = str(Path(backup.name))
        output = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=tasks_path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(output)
            if tasks_path.read_bytes() != original:
                raise RuntimeError('Le fichier a changé pendant la préparation ; relancer après inspection')
            temporary.replace(tasks_path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ids', nargs='+', choices=IDS, default=list(IDS))
    p.add_argument('--dossier', type=Path, default=BASE / 'tests-a-completer')
    p.add_argument('--appliquer', action='store_true')
    a = p.parse_args()
    try:
        result = integrate(BASE / 'taches.jsonl', a.dossier, a.ids, a.appliquer)
    except (ValueError, SyntaxError, OSError, RuntimeError) as exc:
        p.exit(1, str(exc) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
