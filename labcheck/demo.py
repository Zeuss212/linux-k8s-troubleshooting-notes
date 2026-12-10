"""Run all synthetic before and after observations with no external services."""

from .checks import docker_port, linux_read_access, readiness_probe


def main() -> None:
    scenarios = [
        ("Linux read permission", linux_read_access(owner_uid=1000, effective_uid=1001, mode=0o600), "permission_denied", linux_read_access(owner_uid=1000, effective_uid=1001, mode=0o644), "readable"),
        ("Docker target port", docker_port(published_host_port=18080, target_port=8080, listening_port=8000, host_request_port=18080), "wrong_target_port", docker_port(published_host_port=18080, target_port=8000, listening_port=8000, host_request_port=18080), "port_mapping_matches"),
        ("Kubernetes readiness", readiness_probe(probe_path="/healthz", served_paths=["/"], app_responds=True, probe_http_status=404), "probe_path_mismatch", readiness_probe(probe_path="/", served_paths=["/"], app_responds=True), "probe_path_matches"),
    ]
    for name, before, expected_before, after, expected_after in scenarios:
        assert before.code == expected_before and after.code == expected_after
        print(f"{name}: {before.code} -> {after.code}")


if __name__ == "__main__":
    main()
