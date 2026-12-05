# Layer 1: the cluster. Layer 2: cluster-wide services and per-environment secrets.
# Layer 3 (the application) is NOT managed here: Argo CD deploys it from Git.

resource "kind_cluster" "this" {
  name            = var.cluster_name
  node_image      = var.node_image
  wait_for_ready  = true
  kubeconfig_path = abspath("${path.module}/../.local/kubeconfig")

  kind_config {
    kind        = "Cluster"
    api_version = "kind.x-k8s.io/v1alpha4"
    node {
      role = "control-plane"
    }
  }
}

provider "kubernetes" {
  host                   = kind_cluster.this.endpoint
  cluster_ca_certificate = kind_cluster.this.cluster_ca_certificate
  client_certificate     = kind_cluster.this.client_certificate
  client_key             = kind_cluster.this.client_key
}

provider "helm" {
  kubernetes = {
    host                   = kind_cluster.this.endpoint
    cluster_ca_certificate = kind_cluster.this.cluster_ca_certificate
    client_certificate     = kind_cluster.this.client_certificate
    client_key             = kind_cluster.this.client_key
  }
}

resource "kubernetes_namespace" "env" {
  for_each = var.environments
  metadata {
    name   = each.key
    labels = { "pulzus/environment" = each.key }
  }
}

# One random password per environment. It exists only in the cluster and in the local
# state file under .local/ (git-ignored); it is never written to the repository.
resource "random_password" "db" {
  for_each = var.environments
  length   = 32
  special  = false
}

resource "kubernetes_secret" "db" {
  for_each = var.environments
  metadata {
    name      = "pulzus-db"
    namespace = kubernetes_namespace.env[each.key].metadata[0].name
  }
  data = { password = random_password.db[each.key].result }
}

resource "helm_release" "argocd" {
  name             = "argocd"
  namespace        = "argocd"
  create_namespace = true
  repository       = "https://argoproj.github.io/argo-helm"
  chart            = "argo-cd"
  version          = var.argocd_chart_version
  wait             = true
  timeout          = 600
  values = [yamlencode({
    dex           = { enabled = false }
    notifications = { enabled = false }
    configs       = { params = { "server.insecure" = true } }
  })]
}
