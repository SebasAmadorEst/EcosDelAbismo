"""Persistencia atómica y recuperación de récords desde partidas completadas."""
import json
import math
import os
import tempfile
from pathlib import Path


def atomic_save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def record(time, deaths):
    if type(time) not in (int, float) or not math.isfinite(time) or time < 0 or type(deaths) is not int or deaths < 0:
        return None
    return {'time': round(time, 2), 'deaths': deaths}


def merge_records(existing, *candidates):
    result = []
    for item in [*(existing if isinstance(existing, list) else []), *candidates]:
        if isinstance(item, dict):
            item = record(item.get('time'), item.get('deaths'))
            if item is not None and item not in result:
                result.append(item)
    return sorted(result, key=lambda a: (a['time'], a['deaths']))[:10]


def recover_records(existing, saves):
    candidates = []
    for save in saves:
        if isinstance(save, dict) and save.get('completed') is True:
            # New saves retain the exact victory snapshot even after continuing.
            if 'victory_record' in save:
                candidates.append(save['victory_record'])
            else:
                candidates.append(record(save.get('elapsed'), save.get('deaths')))
    return merge_records(existing, *candidates)
