import argparse
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path

def scan(folder):
    folder = Path(folder).resolve()
    if not folder.is_dir():
        raise ValueError('Choose an existing directory.')
    candidates = defaultdict(list)
    errors = []
    seen = set()

    def failed(error):
        errors.append(str(error))
    for root, dirs, files in os.walk(folder, followlinks=False, onerror=failed):
        dirs[:] = [name for name in dirs if not (Path(root) / name).is_symlink() and (not getattr(Path(root) / name, 'is_junction', lambda: False)())]
        for name in sorted(files):
            path = Path(root) / name
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                stat = path.stat()
                identity = (stat.st_dev, stat.st_ino)
                if stat.st_ino and identity in seen:
                    continue
                seen.add(identity)
                candidates[stat.st_size].append((path, stat.st_mtime_ns))
            except OSError as error:
                errors.append(f'{path}: {error}')
    groups = []
    hashed = 0
    for size, files in sorted(candidates.items()):
        if len(files) < 2:
            continue
        hashes = defaultdict(list)
        for path, modified in files:
            try:
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    before = os.fstat(stream.fileno())
                    if before.st_size != size or before.st_mtime_ns != modified:
                        raise OSError('File changed before scanning.')
                    while (chunk := stream.read(1024 * 1024)):
                        digest.update(chunk)
                    after = os.fstat(stream.fileno())
                    if (after.st_size, after.st_mtime_ns) != (size, modified):
                        raise OSError('File changed during scanning.')
                hashed += 1
                hashes[digest.hexdigest()].append(str(path))
            except OSError as error:
                errors.append(f'{path}: {error}')
        groups.extend(({'sha256': digest, 'size': size, 'files': sorted(paths)} for digest, paths in hashes.items() if len(paths) > 1))
    return {'groups': groups, 'redundant_bytes': sum((g['size'] * (len(g['files']) - 1) for g in groups)), 'hashed_files': hashed, 'errors': errors}

def main():
    parser = argparse.ArgumentParser(description='Read-only duplicate file report')
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(scan(args.folder), indent=2, ensure_ascii=False))
    except ValueError as error:
        parser.error(str(error))
if __name__ == '__main__':
    main()
