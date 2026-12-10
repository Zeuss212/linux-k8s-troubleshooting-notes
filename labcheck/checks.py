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


def readiness_probe(
    *, probe_path: str, served_paths: list[str], app_responds: bool, probe_http_status: int | None = None,
) -> Finding:
    """Use the final HTTP response for the probe, when available, and known successful paths."""
    if not probe_path.startswith("/") or any(not path.startswith("/") for path in served_paths):
        raise ValueError("paths must begin with /")
    if probe_http_status is not None and (type(probe_http_status) is not int or not 100 <= probe_http_status <= 599):
        raise ValueError("invalid probe HTTP status")
    if not app_responds:
        return Finding("application_unavailable", "The application does not answer a direct request.")
    if probe_http_status is None:
        if probe_path not in served_paths:
            return Finding("probe_unverified", "Collect the response from the configured probe path.")
    elif probe_http_status == 404 and served_paths and probe_path not in served_paths:
        return Finding("probe_path_mismatch", "The configured path returned 404 while another path responded.")
    elif not 200 <= probe_http_status < 400:
        return Finding("probe_http_failure", f"The probe returned HTTP {probe_http_status}. Inspect the handler and logs.")
    return Finding("probe_path_matches", "The responding application served the probe path successfully.")
