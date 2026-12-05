terraform {
  required_version = ">= 1.12.0"
  required_providers {
    # GUESS: version constraints not yet checked against the registry; CI `tofu init` will
    # resolve them and the generated .terraform.lock.hcl gets committed.
    kind       = { source = "tehcyx/kind", version = "~> 0.9" }
    kubernetes = { source = "hashicorp/kubernetes", version = "~> 2.35" }
    helm       = { source = "hashicorp/helm", version = "~> 3.0" }
    random     = { source = "hashicorp/random", version = "~> 3.6" }
  }
  # Local state in the git-ignored .local/ folder: a one-person lab with no shared state.
  backend "local" { path = "../.local/tofu/terraform.tfstate" }
}
