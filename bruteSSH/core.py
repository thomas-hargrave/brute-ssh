import concurrent.futures
import logging
import os
from sys import argv, version_info
from typing import List, Optional, Sequence, Tuple

from .cli import build_parser
from .file_loader import read_list_from_file
from .logging_config import configure_logger
from .ssh_connect import ssh_connect


class PasswordCheck:
    __version__ = "3.2"
    default_port: int = 22

    def __init__(
        self,
        started_from_cli: bool = False,
        exit_when_finished: bool = True,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self.logger = logger or configure_logger(__name__)
        self.users: List[str] = []
        self.passwords: List[str] = []
        self.hosts: List[str] = []
        self.successful_connections: List[Tuple[str, int, str, str]] = []
        self.num_threads: int = 500
        self.pool: Optional[concurrent.futures.ThreadPoolExecutor] = None
        self.cli_mode: bool = False
        self.exit_when_finished: bool = True
        self.found_success: bool = False

        self.set_cli_mode(started_from_cli)
        self.set_exit_mode(exit_when_finished)

        if self.cli_mode:
            self.logger.debug("Program started from CLI; will parse arguments and run tests")
            self.parse_args()
            self.run_tests()
        else:
            self.logger.debug("Program initialized programmatically; set options and run tests manually")

    def parse_args(self, argv: Optional[Sequence[str]] = None) -> None:
        version = "%s %s, Python %d.%d.%d, Paramiko %s" % (
            self.__class__.__name__,
            self.__version__,
            version_info[0],
            version_info[1],
            version_info[2],
            __import__("paramiko").__version__,
        )
        parser = build_parser(version=version)
        results = parser.parse_args(argv)

        if results.quiet:
            self.set_verbosity(-1)
        else:
            self.set_verbosity(results.verbosity)

        if results.logfile is not None:
            self.logger.debug("Adding logfile handler: %s", results.logfile)
            fh = logging.FileHandler(results.logfile)
            fh.setFormatter(logging.Formatter('%(asctime)s [%(levelname)7s] %(message)s'))
            self.logger.addHandler(fh)

        if results.verbosity >= 2:
            self.logger.info("Will be very verbose (log messages will contain passwords!)")

        if results.host is not None:
            self.hosts.append(results.host)
        elif results.hostfile is not None:
            self.load_hosts_from_file(results.hostfile)

        if results.user is not None:
            self.users.append(results.user)
        elif results.userfile is not None:
            self.load_usernames_from_file(results.userfile)

        if results.passwd is not None:
            self.passwords.append(results.passwd)
        elif results.passwdfile is not None:
            self.load_passwords_from_file(results.passwdfile)

        self.set_max_threads(results.max_threads)
        self.logger.debug("Successfully parsed command line arguments: %s", results)

    def set_logger(self, logger: logging.Logger) -> None:
        self.logger = logger

    def set_verbosity(self, verbosity: int) -> None:
        if verbosity < 0:
            self.logger.setLevel(logging.CRITICAL)
        elif verbosity == 0:
            self.logger.setLevel(logging.WARN)
        elif verbosity == 1:
            self.logger.setLevel(logging.INFO)
        else:
            self.logger.setLevel(logging.DEBUG)

        if verbosity >= 5:
            logging.getLogger("paramiko").setLevel(logging.DEBUG)
        elif verbosity >= 4:
            logging.getLogger("paramiko").setLevel(logging.INFO)
        elif verbosity >= 3:
            logging.getLogger("paramiko").setLevel(logging.ERROR)
        else:
            logging.getLogger("paramiko").setLevel(logging.CRITICAL)

        self.logger.debug(
            "Updated log levels to %s: %s, paramiko: %s",
            os.path.basename(argv[0]),
            logging.getLevelName(self.logger.level),
            logging.getLevelName(logging.getLogger("paramiko").level),
        )

    def set_max_threads(self, max_threads: int) -> None:
        self.num_threads = int(max_threads)
        self.logger.debug("Set maximum number of workers to %d", self.num_threads)

    def set_cli_mode(self, started_from_cli: bool) -> None:
        self.logger.debug("Enable CLI mode? %r", started_from_cli)
        self.cli_mode = started_from_cli
        if started_from_cli:
            self.set_exit_mode(True)

    def set_exit_mode(self, exit_when_finished: bool) -> None:
        self.logger.debug("Exit when finished? %r", exit_when_finished)
        self.exit_when_finished = exit_when_finished

    def set_number_of_workers(self, number_of_workers: int) -> None:
        self.num_threads = number_of_workers
        self._create_worker_pool(number_of_workers)

    def _create_worker_pool(self, num_workers: Optional[int] = None) -> concurrent.futures.ThreadPoolExecutor:
        workers = self.num_threads if num_workers is None else num_workers
        self.logger.debug("Creating worker pool with %d workers", workers)
        self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
        return self.pool

    def load_usernames_from_file(self, filename: str) -> List[str]:
        usernames = self._read_list_from_file(filename)
        self.logger.debug("Loaded %d usernames from file %s", len(usernames), filename)
        self.users = usernames
        return usernames

    def load_passwords_from_file(self, filename: str) -> List[str]:
        passwords = self._read_list_from_file(filename)
        self.logger.debug("Loaded %d passwords from file %s", len(passwords), filename)
        self.passwords = passwords
        return passwords

    def load_hosts_from_file(self, filename: str) -> List[str]:
        hosts = self._read_list_from_file(filename)
        self.logger.debug("Loaded %d hosts/addresses from file %s", len(hosts), filename)
        self.hosts = hosts
        return hosts

    def set_hosts_to_scan(self, list_of_ips: List[str]) -> None:
        self.logger.debug("Set %d hosts/addresses to scan", len(list_of_ips))
        self.hosts = list_of_ips

    def get_successful_connections(self) -> List[Tuple[str, int, str, str]]:
        self.logger.debug("Return list with %d successful connections", len(self.successful_connections))
        return self.successful_connections

    def _read_list_from_file(self, filename: str) -> List[str]:
        self.logger.debug("Read list of items from %s", filename)
        try:
            items = read_list_from_file(filename)
        except IOError as exc:
            self.logger.error("Could not open file: %s", exc)
            raise

        self.logger.debug("Return list with %d elements", len(items))
        return items

    def run_tests(self, list_of_tuples_to_check: Optional[List[Tuple[str, int, str, str]]] = None) -> int:
        if not list_of_tuples_to_check:
            self.logger.info("Running %d tests...", len(self.hosts) * len(self.users) * len(self.passwords))
        else:
            self.logger.info("Got list of %d tuples to (re)check", len(list_of_tuples_to_check))

        self.try_to_connect(list_of_tuples_to_check)
        return self.evaluate(len(self.successful_connections))

    def evaluate(self, code: int, max_code: int = 127) -> Optional[int]:
        retval = min(127, max_code, code)
        self.logger.debug("Evaluate the code %d (max_code = %d)", code, min(127, max_code))
        self.logger.debug("Return value set to %d", retval)
        self.logger.debug("Will exit? %r", self.exit_when_finished)

        if self.exit_when_finished:
            self.logger.debug("Will exit")
            exit(retval)
        return retval

    def try_to_connect(self, list_of_tuples_to_check: Optional[List[Tuple[str, int, str, str]]] = None) -> None:
        if not list_of_tuples_to_check:
            self.logger.debug("         Number of hosts to test: %d", len(self.hosts))
            self.logger.debug("             Number of usernames: %d", len(self.users))
            self.logger.debug("             Number of passwords: %d", len(self.passwords))
            self.logger.debug("Total number of tests to conduct: %d", len(self.hosts) * len(self.users) * len(self.passwords))
        else:
            self.logger.debug("Got list of %d tuples to check", len(list_of_tuples_to_check))

        num_workers = len(list_of_tuples_to_check) if list_of_tuples_to_check else len(self.hosts) * len(self.users) * len(self.passwords)
        if self.num_threads > 0:
            num_workers = min(self.num_threads, num_workers)

        self.successful_connections = []
        self.found_success = False
        self.logger.debug("Initializing worker pool with %d workers", num_workers)
        self._create_worker_pool(num_workers)

        futures: List[concurrent.futures.Future] = []

        if self.pool is None:
            self.logger.error("Worker pool not initialized. Skipping ...")
            return

        if not list_of_tuples_to_check:
            for hostline in self.hosts:
                hostline = hostline.strip()
                try:
                    host, port = hostline.split(":", 1)
                except ValueError:
                    host = hostline
                    port = self.default_port

                try:
                    port = int(port)
                except ValueError:
                    port = self.default_port

                for user in self.users:
                    for passwd in self.passwords:
                        if self.found_success:
                            break
                        futures.append(self.pool.submit(self._connect_and_record, user, passwd, host, port))
                    if self.found_success:
                        break
                if self.found_success:
                    break
        else:
            for host, port, username, password in list_of_tuples_to_check:
                if self.found_success:
                    break
                self.logger.debug("Testing tuple %s:%s@%s:%d", username, password, host, port)
                futures.append(self.pool.submit(self._connect_and_record, username, password, host, port))

        self.logger.debug("Waiting for tasks to complete")
        results = concurrent.futures.wait(futures, timeout=120)
        self.logger.debug("%d tasks completed: %s", len(results.done), results)

        if self.pool:
            self.pool.shutdown(wait=True)

        self.logger.debug("Successful connections: %d %s", len(self.successful_connections), self.successful_connections)

    def _connect_and_record(self, user: str, passwd: str, host: str, port: int) -> None:
        result = ssh_connect(user, passwd, host, port, logger=self.logger)
        if result is not None:
            self.successful_connections.append(result)
            self.found_success = True
