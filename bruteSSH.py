#!/usr/bin/env python3

import importlib.util
import os
import sys


def main() -> None:
    package_dir = os.path.join(os.path.dirname(__file__), "bruteSSH")
    init_path = os.path.join(package_dir, "__init__.py")

    spec = importlib.util.spec_from_file_location(
        "bruteSSH",
        init_path,
        submodule_search_locations=[package_dir],
    )
    if spec is None or spec.loader is None:
        raise ImportError("Could not load bruteSSH package")

    package = importlib.util.module_from_spec(spec)
    sys.modules["bruteSSH"] = package
    spec.loader.exec_module(package)

    from bruteSSH import PasswordCheck

    PasswordCheck(started_from_cli=True)


if __name__ == "__main__":
    main()
