"""Classify observed failures from explicit evidence, without changing a host."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    code: str
    explanation: str


def linux_read_access(*, owner_uid: int, effective_uid: int, mode: int, group_member: bool = False) -> Finding:
    """Evaluate POSIX read bits for a regular file, ignoring ACLs and root bypass."""
    if min(owner_uid, effective_uid, mode) < 0 or mode > 0o777:
        raise ValueError("invalid uid or mode")
    bit = 0o400 if owner_uid == effective_uid else (0o040 if group_member else 0o004)
    if mode & bit:
        return Finding("readable", "The effective identity has a read bit for this file.")
    return Finding("permission_denied", "The effective identity lacks the applicable read bit.")


def docker_port(*, published_host_port: int, target_port: int, listening_port: int, host_request_port: int) -> Finding:
    if any(not 1 <= value <= 65535 for value in (published_host_port, target_port, listening_port, host_request_port)):
        raise ValueError("port out of range")
    if host_request_port != published_host_port:
        return Finding("wrong_host_port", "The client is calling a different host port from the published port.")
    if target_port != listening_port:
        return Finding("wrong_target_port", "Docker forwards to a port where the process is not listening.")
    return Finding("port_mapping_matches", "The request, published port, target port, and listener align.")


def readiness_probe(*, probe_path: str, served_paths: list[str], app_responds: bool) -> Finding:
    if not probe_path.startswith("/") or any(not path.startswith("/") for path in served_paths):
        raise ValueError("paths must begin with /")
    if not app_responds:
        return Finding("application_unavailable", "The application does not answer a direct request.")
    if probe_path not in served_paths:
        return Finding("probe_path_mismatch", "The probe path differs from a known successful application path.")
    return Finding("probe_path_matches", "The probe uses a path that the responding application serves.")
