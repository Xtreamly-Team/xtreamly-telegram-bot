variable "project_id" {
  type        = string
  description = "The GCP project ID to deploy resources into."
}

variable "region" {
  type        = string
  description = "The GCP region to deploy resources into."
  default     = "us-central1"
}

variable "github_org" {
  type        = string
  description = "Your GitHub organization or username."
}

variable "github_repo" {
  type        = string
  description = "Your GitHub repository name."
}

variable "telegram_bot_token" {
  type        = string
  description = "Your Telegram bot token. This will be stored in Secret Manager."
  sensitive   = true
}
