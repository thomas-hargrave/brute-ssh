import argparse
import os
from typing import Optional, Sequence


def build_parser(version: str = "") -> argparse.ArgumentParser:
    package_dir = os.path.dirname(__file__)
    default_assets = os.path.join(package_dir, "assets")
    default_hostfile = os.path.join(default_assets, "hosts.txt")
    default_userfile = os.path.join(default_assets, "users.txt")
    default_passwdfile = os.path.join(default_assets, "passwords.txt")

    parser = argparse.ArgumentParser(
        description=(
            "This is a program to test if SSH connections can be established using a list of "
            "different credentials. If a(t least one) connection could be established by the "
            "software the exit code of this program will be 1, if no connection could be established "
            "it will return with exit code 0. This program is used for testing if cloud users have "
            "changed the default passwords of user accounts existing in VM images created by the Cloud "
            "provider. When specifying a password file and a username file each username will be tested "
            "with every password. These tests will be performed on every host! This may result in a "
            "potentially large number of tests (# usernames x # passwords x # hosts). Be aware of that."
        ),
        epilog=version,
        conflict_handler="resolve",
    )

    hostgroup = parser.add_mutually_exclusive_group(required=False)
    hostgroup.add_argument("-h", "--host", dest="host", help="Host/IP to connect", default=None)
    hostgroup.add_argument("-hf", "--hostfile", dest="hostfile", help="File containing a list of hosts/IPs to test", default=default_hostfile)

    usergroup = parser.add_mutually_exclusive_group(required=False)
    usergroup.add_argument("-u", "--user", dest="user", help="Username to connect with", default=None)
    usergroup.add_argument("-uf", "--userfile", dest="userfile", help="File containing a list of usernames to use", default=default_userfile)

    passgroup = parser.add_mutually_exclusive_group(required=False)
    passgroup.add_argument("-p", "--passwd", dest="passwd", help="Password to test", default=None)
    passgroup.add_argument("-pf", "--passwdfile", dest="passwdfile", help="File containing a list of passwords", default=default_passwdfile)

    verbositygroup = parser.add_mutually_exclusive_group(required=False)
    verbositygroup.add_argument("-v", "--verbose", action="count", dest="verbosity", help="Set verbosity (the more v's the more verbose)", default=0)
    verbositygroup.add_argument("-q", "--quiet", action="store_true", dest="quiet", help="Do not print anything to stdout")

    parser.add_argument("-l", "--logfile", dest="logfile", help="Append output also to a logfile")
    parser.add_argument("-t", "--threads", dest="max_threads", type=int, help="Maximum number of threads to use (default is %(default)s)", default=500)
    parser.add_argument("--version", action="version", version=version)

    return parser


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = build_parser()
    return parser.parse_args(argv)
