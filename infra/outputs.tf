output "kubeconfig_path" {
  value = kind_cluster.this.kubeconfig_path
}

output "namespaces" {
  value = sort([for ns in kubernetes_namespace.env : ns.metadata[0].name])
}
