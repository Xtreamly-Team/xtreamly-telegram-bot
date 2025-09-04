variable "project_id" {
  type        = string
  description = "The GCP project ID to deploy resources into."
}

variable "region" {
  type        = string
  description = "The GCP region to deploy resources into."
  default     = "us-central1"
}

variable "zone" {
  type        = string
  description = "The GCP zone to deploy the VM into."
  default     = "us-central1-a"
}

variable "enable_cicd_integration" {
  type        = bool
  description = "Set to true to create the resources for GitHub Actions CI/CD integration (Workload Identity, etc.)."
  default     = false
}

variable "github_org" {
  type        = string
  description = "Your GitHub organization or username."
  default     = ""
}

variable "github_repo" {
  type        = string
  description = "Your GitHub repository name."
  default     = ""
}
