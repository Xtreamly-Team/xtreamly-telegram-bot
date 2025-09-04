# Xtreamly Telegram Bot

A simple Telegram bot built with `python-telegram-bot` that responds to `/start` and `/help` commands. This project is configured for continuous integration and deployment to Google Cloud Run using Terraform for infrastructure management.

## Features

- `/start`: Welcome message
- `/help`: Display available commands
- **CI/CD Pipeline:** Automated builds and deployments with GitHub Actions.
- **Infrastructure as Code:** All GCP resources are managed by Terraform for repeatability and version control.
- **Secure:** Uses GCP Secret Manager for bot token and keyless authentication from GitHub Actions via Workload Identity Federation.
- **Dockerized:** For consistent development and production environments.
- **Deployment-ready:** For serverless, cost-effective deployment on Google Cloud Run.

## Deployment to Google Cloud Run with Terraform

This is the recommended way to run the bot. It uses Terraform to automatically provision all the necessary cloud infrastructure.

### Prerequisites

1.  A Google Cloud Platform (GCP) project.
2.  The `gcloud` CLI installed and authenticated. Run `gcloud auth application-default login`.
3.  Terraform installed.
4.  A Telegram bot token from [@BotFather](https://t.me/botfather).

### Step 1: Configure Terraform Variables

Navigate to the `terraform` directory.

```bash
cd terraform
```

Copy the example variables file.

```bash
cp terraform.tfvars.example terraform.tfvars
```

Now, edit `terraform.tfvars` and fill in your specific details:

- `project_id`: Your GCP project ID.
- `github_org`: Your GitHub organization or username.
- `github_repo`: The name of your GitHub repository.
- `telegram_bot_token`: Your secret token from BotFather.

**Important:** The `terraform.tfvars` file contains secrets and is ignored by git. **Do not commit this file.**

### Step 2: Provision the Infrastructure

Initialize Terraform. This will download the necessary provider plugins.

```bash
terraform init
```

Now, apply the configuration. This will create all the GCP resources defined in the `.tf` files (Artifact Registry, Secret Manager, IAM roles, etc.).

```bash
terraform apply
```

Terraform will show you a plan of what it's going to create. Type `yes` to approve it. After a few minutes, your entire cloud infrastructure will be ready.

### Step 3: Update GitHub Actions Workflows

In the `.github/workflows/ci.yml` and `.github/workflows/deploy.yml` files, find and replace the placeholder `YOUR_GCP_PROJECT_ID` with your actual GCP project ID.

### Step 4: Push to GitHub to Deploy

Commit all the new files (`terraform/*`, `.gitignore`, and the updated `README.md` and workflow files) and push them to your `main` branch.

```bash
git add .
git commit -m "feat: Add Terraform for infrastructure and update CI/CD"
git push origin main
```

This push will trigger the CI/CD pipeline. The CI job will build your Docker image and push it to the Artifact Registry that Terraform created. Then, the CD job will deploy that image to Cloud Run, securely injecting the bot token from Secret Manager.

## Monitoring Your Bot

With Cloud Run, you get monitoring out of the box.

1.  Go to the **Cloud Run** section of the Google Cloud Console.
2.  Click on your **`xtreamly-telegram-bot`** service.
3.  You'll find tabs for **Metrics** (CPU, memory, requests) and **Logs**, which is the best place to check for errors.

## Local Development

We now use `uv` for faster package installation.

1.  **Create a `.env` file** in the root directory:
    ```bash
    cp env.example .env
    ```
    Then, add your bot token to the `.env` file.

2.  **Build and run with Docker Compose:**
    ```bash
    docker-compose up --build
    ```
