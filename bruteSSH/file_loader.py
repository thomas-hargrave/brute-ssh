import os
from typing import List


def normalize_path(filename: str) -> str:
    if os.path.isabs(filename):
        return filename

    base_dir = os.path.dirname(os.path.realpath(__file__))
    return os.path.join(base_dir, filename)


def read_list_from_file(filename: str) -> List[str]:
    filename = normalize_path(filename)
    items: List[str] = []

    with open(filename, encoding='utf-8') as handle:
        for line in handle:
            value = line.strip()
            if value:
                items.append(value)

    return items
