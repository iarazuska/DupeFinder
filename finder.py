import os
import hashlib
from collections import defaultdict


def get_file_hash(filepath, chunk_size=8192):
    hasher = hashlib.md5()
    try:
        with open(filepath, "rb") as f:
            while chunk := f.read(chunk_size):
                hasher.update(chunk)
        return hasher.hexdigest()
    except (PermissionError, OSError):
        return None


def scan_directory(directory, on_progress=None, on_file_count=None):
    files_by_size = defaultdict(list)
    total_files = 0

    for root, dirs, files in os.walk(directory):
        for filename in files:
            filepath = os.path.join(root, filename)
            try:
                size = os.path.getsize(filepath)
                if size > 0:
                    files_by_size[size].append(filepath)
                    total_files += 1
                    if on_file_count:
                        on_file_count(total_files)
            except OSError:
                continue

    candidates = {
        size: paths for size, paths in files_by_size.items()
        if len(paths) > 1
    }

    duplicates = defaultdict(list)
    processed = 0
    total_candidates = sum(len(v) for v in candidates.values())

    for size, paths in candidates.items():
        for filepath in paths:
            file_hash = get_file_hash(filepath)
            processed += 1
            if on_progress:
                on_progress(processed, total_candidates, filepath)
            if file_hash:
                duplicates[(size, file_hash)].append(filepath)

    result = {
        key: paths for key, paths in duplicates.items()
        if len(paths) > 1
    }

    return result, total_files


def get_total_wasted_space(duplicates):
    total = 0
    for (size, _), paths in duplicates.items():
        total += size * (len(paths) - 1)
    return total


def format_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / 1024**2:.1f} MB"
    else:
        return f"{size_bytes / 1024**3:.2f} GB"


def delete_files(filepaths):
    deleted = []
    errors = []
    for path in filepaths:
        try:
            os.remove(path)
            deleted.append(path)
        except OSError as e:
            errors.append((path, str(e)))
    return deleted, errors