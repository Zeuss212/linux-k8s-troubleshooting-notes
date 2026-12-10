# Kubernetes readiness probe path mismatch

A running container can remain unready when a readiness probe requests a path the application does not serve.

```sh
sh scripts/k8s-readiness.sh
```

The script creates a uniquely named local kind cluster and a private temporary kubeconfig. It preloads `nginx:1.27-alpine` and deploys one synthetic web container. The app serves `/`, while the first readiness probe requests `/healthz`. The script checks the direct responses, waits for a kubelet event reporting a readiness probe HTTP 404 for this Pod, and confirms zero ready replicas before applying the fix. It then patches the probe path to `/`, waits for rollout, and verifies one ready replica. Cleanup deletes only the cluster created for this lab.

The relevant observations in an incident are:

```sh
kubectl describe pod POD_NAME
kubectl logs POD_NAME
kubectl get deployment DEPLOYMENT_NAME -o jsonpath='{.status.readyReplicas}'
```

The pod events should show readiness HTTP failures for `/healthz`. Application logs or a direct request must show whether `/` responds. If the application itself does not respond, a probe-path change does not establish a healthy service. The lab's before and after checks preserve the same image and change only the probe path.

Use a path that reflects the application's intended readiness semantics. Verify with deployment readiness and a direct application request. A successful probe alone confirms only the configured probe behavior.
