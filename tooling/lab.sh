#!/usr/bin/env bash
# Kubernetes/GitOps lab, run inside the toolbox container by `pulzus.sh k8s ...`.
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG="$PWD/.local/kubeconfig"
CLUSTER=pulzus
log() { printf '\n== %s\n' "$*"; }

forward() {  # forward <namespace>: API on 18080, demo target on 18081 (host network)
  kubectl -n "$1" port-forward svc/pulzus-api 18080:8080 >/dev/null 2>&1 &
  kubectl -n "$1" port-forward svc/pulzus-target 18081:8080 >/dev/null 2>&1 &
  trap 'kill $(jobs -p) 2>/dev/null || true' EXIT
  for _ in $(seq 30); do curl -fsS localhost:18080/readyz >/dev/null 2>&1 && return; sleep 1; done
  echo "API not reachable through port-forward" >&2; return 1
}

run_e2e() {  # the same tests as in Compose, pointed at the cluster
  docker build -q --target test -t pulzus:test . >/dev/null
  docker run --rm --network host \
    -e API_URL=http://localhost:18080 \
    -e TARGET_URL=http://pulzus-target:8080 \
    -e TARGET_ADMIN_URL=http://localhost:18081 \
    pulzus:test pytest -q -p no:cacheprovider tests/e2e/test_flows.py
}

case "${1:-help}" in
  up)  # OpenTofu: cluster, namespaces, secrets, Argo CD. Then hand the app over to Argo CD.
    log "OpenTofu apply"
    tofu -chdir=infra init -input=false
    tofu -chdir=infra apply -input=false -auto-approve
    log "Ansible: namespace guardrails, Argo CD project and applications"
    "$0" configure
    for env in staging production; do
      if ! grep -q '^  digest: "sha256:' "deploy/envs/$env/values.yaml"; then
        echo "$env: no released digest in Git yet, not waiting for it"; continue
      fi
      kubectl -n argocd wait "application/pulzus-$env" --for=jsonpath='{.status.sync.status}'=Synced --timeout=600s
      kubectl -n argocd wait "application/pulzus-$env" --for=jsonpath='{.status.health.status}'=Healthy --timeout=600s
    done
    "$0" status ;;

  configure)  # configuration layer (Ansible), see ansible/site.yml
    ANSIBLE_CONFIG=ansible/ansible.cfg ansible-playbook ansible/site.yml ;;

  configure-check)  # idempotency: an immediate second run must change nothing
    out=$(ANSIBLE_CONFIG=ansible/ansible.cfg ansible-playbook ansible/site.yml)
    echo "$out" | tail -4
    echo "$out" | grep -Eq 'changed=0 +unreachable=0 +failed=0' && echo "IDEMPOTENT: ansible changed=0" ;;

  plan)  # idempotency check: a second plan right after apply must report no changes
    tofu -chdir=infra init -input=false >/dev/null
    tofu -chdir=infra plan -input=false -detailed-exitcode -lock=false && echo "IDEMPOTENT: no changes" ;;

  status)
    kubectl -n argocd get applications -o custom-columns=NAME:.metadata.name,SYNC:.status.sync.status,HEALTH:.status.health.status,REVISION:.status.sync.revision
    for env in staging production; do
      echo; echo "[$env]"; kubectl -n "$env" get deploy,statefulset,pods -o wide
      kubectl -n "$env" get deploy pulzus-api -o jsonpath='image: {.spec.template.spec.containers[0].image}{"\n"}'
    done ;;

  e2e)
    forward "${2:-staging}"; run_e2e ;;

  drift)  # self-heal evidence: scale by hand, watch Argo CD put the Git state back
    want=$(kubectl -n staging get deploy pulzus-api -o jsonpath='{.spec.replicas}')
    kubectl -n staging scale deploy/pulzus-api --replicas=$((want + 2))
    for _ in $(seq 60); do
      now=$(kubectl -n staging get deploy pulzus-api -o jsonpath='{.spec.replicas}')
      [ "$now" = "$want" ] && { echo "self-healed back to $want replicas"; exit 0; }
      sleep 2
    done
    echo "drift was not corrected" >&2; exit 1 ;;

  smoke)  # CI path without Argo CD: plain kind + helm install of the locally built image.
    kind get clusters | grep -qx "$CLUSTER" || kind create cluster --name "$CLUSTER" --image kindest/node:v1.34.11 --kubeconfig "$KUBECONFIG" --wait 120s
    docker build -q --target base -t pulzus:smoke . >/dev/null
    kind load docker-image pulzus:smoke --name "$CLUSTER"
    kubectl create namespace staging --dry-run=client -o yaml | kubectl apply -f -
    kubectl -n staging create secret generic pulzus-db \
      --from-literal=password="$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')" \
      --dry-run=client -o yaml | kubectl apply -f -
    helm upgrade --install pulzus deploy/chart/pulzus -n staging \
      -f deploy/envs/staging/values.yaml \
      --set image.repository=pulzus --set image.tag=smoke --set image.digest= --set image.pullPolicy=Never \
      --wait --timeout 300s
    forward staging; run_e2e ;;

  helm-rollback-drill)  # a broken release is held back by readiness, then rolled back
    forward staging
    rev=$(helm -n staging history pulzus -o json | python3 -c 'import json,sys;print(json.load(sys.stdin)[-1]["revision"])')
    if helm upgrade pulzus deploy/chart/pulzus -n staging --reuse-values --set image.tag=does-not-exist --wait --timeout 60s; then
      echo "broken release unexpectedly became ready" >&2; exit 1
    fi
    kubectl -n staging get pods
    curl -fsS localhost:18080/readyz && echo " <- old replicas kept serving during the failed rollout"
    helm -n staging rollback pulzus "$rev" --wait
    helm -n staging history pulzus
    curl -fsS localhost:18080/readyz && echo " <- serving after rollback" ;;

  down)
    tofu -chdir=infra destroy -input=false -auto-approve || kind delete cluster --name "$CLUSTER" ;;

  *) echo "usage: pulzus.sh k8s {up|configure|configure-check|plan|status|e2e [env]|drift|smoke|helm-rollback-drill|down}" ;;
esac
