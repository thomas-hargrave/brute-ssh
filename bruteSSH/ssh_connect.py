import paramiko
from logging import Logger
from paramiko.ssh_exception import SSHException
from typing import Optional, Tuple


def ssh_connect(
    user: str,
    passwd: str,
    host: str,
    port: int = 22,
    cmd: Optional[str] = "uname -a",
    logger: Optional[Logger] = None,
) -> Optional[Tuple[str, int, str, str]]:
    if logger is None:
        raise ValueError("A logger instance is required")

    logger.debug("Trying to connect: %s:%s@%s:%d", user, passwd, host, port)

    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        ssh.connect(
            hostname=host,
            port=int(port),
            username=user,
            password=passwd,
            timeout=30,
            allow_agent=False,
            look_for_keys=False,
            compress=False,
            sock=None,
            gss_auth=False,
            gss_kex=False,
            gss_deleg_creds=False,
            gss_host=None,
            banner_timeout=30,
        )

        if cmd is not None:
            stdin, stdout, stderr = ssh.exec_command(cmd)
            retval = stdout.channel.recv_exit_status()
            logger.debug("Command: %s", cmd)
            logger.debug(" retval: %s", retval)
            logger.debug(" stdout: %s", stdout.readlines())
            logger.debug(" stderr: %s", stderr.readlines())

        logger.warning("Connection established to %s:%d as %s using password %s", host, port, user, passwd)
        return host, port, user, passwd

    except SSHException as exc:
        logger.debug("SSH protocol failure for %s:%d: %s", host, port, exc)
        return None
    except Exception as exc:
        logger.debug("Could not establish connection %s:%s@%s:%d: %s", user, passwd, host, port, exc)
        return None
    finally:
        ssh.close()
