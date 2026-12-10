#!/bin/sh
set -eu

command -v kind >/dev/null
command -v kubectl >/dev/null
docker image inspect nginx:1.27-alpine >/dev/null 2>&1 || docker pull nginx:1.27-alpine
lab_dir=$(mktemp -d)
cluster="portfolio-probe-$(date +%s)-$$"
config="$lab_dir/kubeconfig"
export KUBECONFIG="$config"
cleanup() {
  kind delete cluster --name "$cluster" >/dev/null 2>&1 || true
  rm -rf "$lab_dir"
}
trap cleanup EXIT HUP INT TERM

kind create cluster --name "$cluster" --kubeconfig "$config" --image 'kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed'
# Import only the architecture the node will run. Desktop image stores can keep
# a multi-platform index with blobs downloaded for just the local platform.
platform=$(docker image inspect nginx:1.27-alpine --format '{{.Os}}/{{.Architecture}}')
docker image save --platform "$platform" -o "$lab_dir/nginx.tar" nginx:1.27-alpine
kind load image-archive "$lab_dir/nginx.tar" --name "$cluster"
kubectl --kubeconfig "$config" --context "kind-$cluster" apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: probe-demo
spec:
  replicas: 1
  selector:
    matchLabels:
      app: probe-demo
  template:
    metadata:
      labels:
        app: probe-demo
    spec:
      containers:
        - name: web
          image: nginx:1.27-alpine
          imagePullPolicy: Never
          ports:
            - containerPort: 80
          readinessProbe:
            httpGet:
              path: /healthz
              port: 80
            periodSeconds: 2
YAML
kubectl --kubeconfig "$config" --context "kind-$cluster" wait --for=create pod -l app=probe-demo --timeout=120s
kubectl --kubeconfig "$config" --context "kind-$cluster" wait --for=jsonpath='{.status.phase}'=Running pod -l app=probe-demo --timeout=120s
kubectl --kubeconfig "$config" --context "kind-$cluster" exec deployment/probe-demo -- wget -qO- http://127.0.0.1/ >/dev/null
if kubectl --kubeconfig "$config" --context "kind-$cluster" exec deployment/probe-demo -- wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1; then
  echo 'Expected /healthz to fail while / answers' >&2
  exit 1
fi
# Wait for the kubelet's diagnosis. A Running Pod can still be starting up.
pod_uid=$(kubectl get pod -l app=probe-demo -o jsonpath='{.items[0].metadata.uid}')
observed=0
for _ in $(seq 1 30); do
  events=$(kubectl get events --field-selector "involvedObject.uid=$pod_uid,reason=Unhealthy" -o jsonpath='{range .items[*]}{.message}{"\n"}{end}')
  case "$events" in
    *"Readiness probe failed:"*"statuscode: 404"*) observed=1; break ;;
  esac
  sleep 1
done
if test "$observed" != 1; then
  echo "Expected a readiness probe event with HTTP 404; observed: $events" >&2
  exit 1
fi
printf '%s\n' "$events"
before=$(kubectl --kubeconfig "$config" --context "kind-$cluster" get deployment probe-demo -o jsonpath='{.status.readyReplicas}')
test "${before:-0}" = 0
printf 'Before: application pod runs but readiness probe /healthz leaves 0 ready replicas\n'

kubectl --kubeconfig "$config" --context "kind-$cluster" patch deployment probe-demo --type=json -p='[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/"}]'
kubectl --kubeconfig "$config" --context "kind-$cluster" rollout status deployment/probe-demo --timeout=120s
after=$(kubectl --kubeconfig "$config" --context "kind-$cluster" get deployment probe-demo -o jsonpath='{.status.readyReplicas}')
test "$after" = 1
printf 'After: readiness probe / yields 1 ready replica\n'
