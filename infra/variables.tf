variable "cluster_name" {
  type    = string
  default = "pulzus"
}

variable "node_image" {
  type    = string
  default = "kindest/node:v1.34.11"
}

variable "environments" {
  description = "Isolated environments, one namespace each"
  type        = set(string)
  default     = ["staging", "production"]
}

variable "argocd_chart_version" {
  type    = string
  default = "9.1.0" # validated by the gitops workflow (Argo CD install + sync)
}
