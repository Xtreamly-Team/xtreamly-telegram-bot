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

## Deployment to Google Cloud with Terraform & CI/CD

This is the recommended way to run the bot. It uses Terraform to automatically provision all the necessary cloud infrastructure and GitHub Actions to automate deployments.

### Prerequisites

1.  A Google Cloud Platform (GCP) project.
2.  The `gcloud` CLI installed and authenticated (`gcloud auth application-default login`).
3.  Terraform installed.
4.  A Telegram bot token from [@BotFather](https://t.me/botfather) stored in GCP Secret Manager.
5.  Your GitHub repository.

### Step 1: Provision the Infrastructure

This is a one-time setup to create the GCP resources (VM, Artifact Registry, Service Accounts, etc.).

1.  Navigate to the `terraform` directory.
    ```bash
    cd terraform
    ```
2.  Create your variables file.
    ```bash
    cp terraform.tfvars.example terraform.tfvars
    ```
3.  Edit `terraform.tfvars` and fill in your GitHub organization/username.
    ```hcl
    # terraform/terraform.tfvars
    project_id                = "xtreamly-ai"
    enable_cicd_integration   = true
    github_org                = "Your-GitHub-Username" # <-- CHANGE THIS
    github_repo               = "xtreamly-telegram-bot"
    ```
4.  Initialize and apply the Terraform configuration.
    ```bash
    terraform init
    terraform apply
    ```
    This will create all the resources. At the end, it will display the outputs needed for the next step.

### Step 2: Create Production Bot Token Secret

Create the production bot token in GCP Secret Manager:

```bash
# Replace with your actual production bot token from @BotFather
gcloud secrets create TELEGRAM_BOT_PROD --data-file=- <<< "your_production_bot_token_here"
```

### Step 3: Configure GitHub Secrets

The CI/CD pipeline needs two values from Terraform to authenticate securely.

1.  Get the outputs from the previous step (or run `terraform output` again).
2.  In your GitHub repository, go to `Settings` > `Secrets and variables` > `Actions`.
3.  Create two new secrets:
    *   `GCP_WORKLOAD_IDENTITY_PROVIDER`: Use the value from the `workload_identity_pool_name` output.
    *   `GCP_SERVICE_ACCOUNT`: Use the value from the `github_actions_service_account_email` output.

### Step 4: Deploy the Bot

Commit and push all the changes. This will trigger the GitHub Action defined in `.github/workflows/deploy.yml` to build and deploy your bot.

```bash
git add .
git commit -m "feat: Configure production infrastructure and CI/CD"
git push origin main
```

From now on, every push to the `main` branch will automatically deploy the latest version of your bot to your VM.

## Monitoring Your Bot

1.  Go to the **Compute Engine** section of the Google Cloud Console to see your VM.
2.  You can SSH into the VM to view Docker logs: `docker logs -f xtreamly-telegram-bot`.

## Development Environments

This project supports two environments:

### Local Development Environment
- Uses Docker Compose for easy local development
- Uses development bot token from `.env` file
- Perfect for testing changes before production deployment

### Production Environment  
- Deployed to Google Cloud Platform (GCP)
- Uses production bot token stored securely in GCP Secret Manager
- Automatically deployed via GitHub Actions CI/CD

## Local Development

We use `uv` for faster package installation and Docker Compose for local development.

### Prerequisites
- Docker and Docker Compose installed
- A development bot token from [@BotFather](https://t.me/botfather)

### Setup Steps

1.  **Create a `.env` file** in the root directory:
    ```bash
    cp env.example .env
    ```

2.  **Edit `.env`** and add your **development** bot token:
    ```bash
    # .env
    TELEGRAM_BOT_TOKEN=your_development_bot_token_here
    ```

3.  **Build and run with Docker Compose:**
    ```bash
    docker-compose up --build
    ```

4.  **Test your bot** by messaging your development bot on Telegram:
    - Send `/start` to get a welcome message
    - Send `/help` to see available commands

The bot will run locally and you can see all logs in your terminal. Press `Ctrl+C` to stop.
# VM moved to Europe region
