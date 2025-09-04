# Enable necessary Google Cloud services
resource "google_project_service" "iam" {
  project = var.project_id
  service = "iam.googleapis.com"
}

resource "google_project_service" "artifactregistry" {
  project = var.project_id
  service = "artifactregistry.googleapis.com"
}

resource "google_project_service" "secretmanager" {
  project = var.project_id
  service = "secretmanager.googleapis.com"
}

# Create an Artifact Registry repository for Docker images
resource "google_artifact_registry_repository" "docker_repo" {
  project       = var.project_id
  location      = var.region
  repository_id = "telegram-bot"
  description   = "Docker repository for Telegram bot"
  format        = "DOCKER"
  depends_on = [
    google_project_service.artifactregistry
  ]
}

# The following resources are for GitHub Actions CI/CD integration.
# They are only created if var.enable_cicd_integration is set to true.

# Create a service account for GitHub Actions
resource "google_service_account" "github_actions_sa" {
  count        = var.enable_cicd_integration ? 1 : 0
  project      = var.project_id
  account_id   = "github-actions-sa"
  display_name = "GitHub Actions Service Account"
  depends_on = [
    google_project_service.iam
  ]
}

# Grant necessary roles to the service account
resource "google_project_iam_member" "artifact_writer" {
  count   = var.enable_cicd_integration ? 1 : 0
  project = var.project_id
  role    = "roles/artifactregistry.writer"
  member  = google_service_account.github_actions_sa[0].member
}

resource "google_project_iam_member" "secret_accessor" {
  count   = var.enable_cicd_integration ? 1 : 0
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = google_service_account.github_actions_sa[0].member
}

resource "google_project_iam_member" "sa_user" {
  count   = var.enable_cicd_integration ? 1 : 0
  project = var.project_id
  role    = "roles/iam.serviceAccountUser"
  member  = google_service_account.github_actions_sa[0].member
}

# Set up Workload Identity Federation for GitHub Actions
resource "google_iam_workload_identity_pool" "github_pool" {
  count                     = var.enable_cicd_integration ? 1 : 0
  project                   = var.project_id
  workload_identity_pool_id = "github-pool"
  display_name              = "GitHub Actions Pool"
  description               = "Workload Identity Pool for GitHub Actions"
}

resource "google_iam_workload_identity_pool_provider" "github_provider" {
  count                              = var.enable_cicd_integration ? 1 : 0
  project                            = var.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.github_pool[0].workload_identity_pool_id
  workload_identity_pool_provider_id = "github-provider"
  display_name                       = "GitHub OIDC Provider"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.actor"      = "assertion.actor"
    "attribute.repository" = "assertion.repository"
  }
  attribute_condition = "assertion.repository == \"${var.github_org}/${var.github_repo}\""
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account_iam_member" "workload_identity_user" {
  count                = var.enable_cicd_integration ? 1 : 0
  service_account_id = google_service_account.github_actions_sa[0].name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github_pool[0].name}/attribute.repository/${var.github_org}/${var.github_repo}"

  depends_on = [google_iam_workload_identity_pool_provider.github_provider]
}

# Create a service account for the GCE VM
resource "google_service_account" "vm_sa" {
  project      = var.project_id
  account_id   = "telegram-bot-vm-sa"
  display_name = "Service Account for Telegram Bot VM"
  depends_on = [
    google_project_service.iam
  ]
}

# Grant VM service account access to Secret Manager
resource "google_project_iam_member" "vm_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = google_service_account.vm_sa.member
}

# Grant VM service account access to Artifact Registry
resource "google_project_iam_member" "vm_artifact_reader" {
  project = var.project_id
  role    = "roles/artifactregistry.reader"
  member  = google_service_account.vm_sa.member
}

# Create a secret in Secret Manager for the bot token
resource "google_secret_manager_secret" "bot_token_secret" {
  project   = var.project_id
  secret_id = "TELEGRAM_BOT_DEV"

  replication {
    auto {}
  }
  depends_on = [
    google_project_service.secretmanager
  ]
}

# Define a firewall rule to allow SSH access (optional, for debugging)
resource "google_compute_firewall" "allow_ssh" {
  name    = "allow-ssh-for-bot-vm"
  network = "default"
  project = var.project_id

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  source_ranges = ["0.0.0.0/0"] # WARNING: This allows SSH from anywhere. For production, restrict this to your IP.
  target_tags   = ["telegram-bot-vm"]
}


# Create a Google Compute Engine instance
resource "google_compute_instance" "bot_vm" {
  project      = var.project_id
  zone         = var.zone
  name         = "telegram-bot-vm"
  machine_type = "e2-micro"
  tags         = ["telegram-bot-vm"]

  boot_disk {
    initialize_params {
      image = "cos-cloud/cos-stable"
    }
  }

  network_interface {
    network = "default"
    access_config {
      // Ephemeral IP
    }
  }

  service_account {
    email  = google_service_account.vm_sa.email
    scopes = ["cloud-platform"]
  }

  metadata_startup_script = <<-EOT
    #!/bin/bash
    # This script runs on the first boot.
    
    # Authenticate Docker to GCP Artifact Registry
    gcloud auth configure-docker ${var.region}-docker.pkg.dev -q

    # Fetch the bot token from Secret Manager
    export TELEGRAM_BOT_TOKEN=$(gcloud secrets versions access latest --secret="${google_secret_manager_secret.bot_token_secret.secret_id}" --project="${var.project_id}")

    # Define image name
    IMAGE_URI="${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.docker_repo.repository_id}/xtreamly-telegram-bot:latest"
    
    # Pull the latest image
    docker pull $IMAGE_URI

    # Stop and remove the old container if it exists
    docker stop xtreamly-telegram-bot || true
    docker rm xtreamly-telegram-bot || true

    # Run the Docker container
    docker run -d --restart=always \
      -e TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN \
      --name xtreamly-telegram-bot \
      $IMAGE_URI
  EOT

  depends_on = [
    google_project_iam_member.vm_secret_accessor,
    google_project_iam_member.vm_artifact_reader
  ]
}
