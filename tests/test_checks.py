import unittest

from labcheck.checks import docker_port, linux_read_access, readiness_probe


class DiagnosticTests(unittest.TestCase):
    def test_permission_differs_by_effective_identity_and_mode(self):
        self.assertEqual(linux_read_access(owner_uid=7, effective_uid=8, mode=0o600).code, "permission_denied")
        self.assertEqual(linux_read_access(owner_uid=7, effective_uid=7, mode=0o600).code, "readable")
        self.assertEqual(linux_read_access(owner_uid=7, effective_uid=8, mode=0o640, group_member=True).code, "readable")

    def test_docker_distinguishes_client_port_from_target_port(self):
        kwargs = dict(published_host_port=18080, target_port=8080, listening_port=8000)
        self.assertEqual(docker_port(**kwargs, host_request_port=18081).code, "wrong_host_port")
        self.assertEqual(docker_port(**kwargs, host_request_port=18080).code, "wrong_target_port")
        self.assertEqual(docker_port(**{**kwargs, "target_port": 8000}, host_request_port=18080).code, "port_mapping_matches")

    def test_probe_mismatch_requires_responding_app(self):
        self.assertEqual(readiness_probe(probe_path="/healthz", served_paths=["/"], app_responds=False).code, "application_unavailable")
        self.assertEqual(readiness_probe(probe_path="/healthz", served_paths=["/"], app_responds=True, probe_http_status=404).code, "probe_path_mismatch")
        self.assertEqual(readiness_probe(probe_path="/", served_paths=["/"], app_responds=True).code, "probe_path_matches")

    def test_missing_probe_response_cannot_establish_a_path_error(self):
        finding = readiness_probe(probe_path="/healthz", served_paths=["/"], app_responds=True)
        self.assertEqual(finding.code, "probe_unverified")

    def test_unready_handler_is_distinct_from_missing_route(self):
        finding = readiness_probe(
            probe_path="/healthz", served_paths=["/"], app_responds=True, probe_http_status=503,
        )
        self.assertEqual(finding.code, "probe_http_failure")

    def test_probe_status_is_from_the_request_under_diagnosis(self):
        kwargs = dict(probe_path="/healthz", served_paths=["/"], app_responds=True)
        self.assertEqual(readiness_probe(**kwargs, probe_http_status=204).code, "probe_path_matches")
        with self.assertRaises(ValueError):
            readiness_probe(**kwargs, probe_http_status=999)

    def test_invalid_observation_is_rejected(self):
        with self.assertRaises(ValueError):
            docker_port(published_host_port=0, target_port=80, listening_port=80, host_request_port=80)
        with self.assertRaises(ValueError):
            readiness_probe(probe_path="healthz", served_paths=["/"], app_responds=True)


if __name__ == "__main__":
    unittest.main()
