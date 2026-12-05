terraform {
  required_version = ">= 1.12.0"
  required_providers {
    # Exact versions resolved and validated by the first CI run (2026-12-05).
    kind       = { source = "tehcyx/kind", version = "= 0.13.0" }
    kubernetes = { source = "hashicorp/kubernetes", version = "= 2.38.0" }
    helm       = { source = "hashicorp/helm", version = "= 3.3.0" }
    random     = { source = "hashicorp/random", version = "= 3.9.1" }
  }
  # Local state in the git-ignored .local/ folder: a one-person lab with no shared state.
  backend "local" { path = "../.local/tofu/terraform.tfstate" }
}
