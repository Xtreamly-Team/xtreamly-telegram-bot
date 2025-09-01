output "artifact_registry_repository_url" {
  description = "The URL of the created Artifact Registry repository."
  value       = google_artifact_registry_repository.docker_repo.name
}

output "github_actions_service_account_email" {
  description = "The email of the service account for GitHub Actions."
  value       = google_service_account.github_actions_sa.email
}

output "workload_identity_pool_name" {
  description = "The name of the Workload Identity Pool."
  value       = google_iam_workload_identity_pool.github_pool.name
}

output "bot_token_secret_name" {
  description = "The name of the secret where the bot token is stored."
  value       = google_secret_manager_secret.bot_token_secret.secret_id
}
