.PHONY: help install test lint format clean docker-build docker-run docker-stop k8s-deploy k8s-delete

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install Python dependencies
	pip install -r requirements.txt
	pip install -r requirements-dev.txt

test: ## Run tests
	python -m pytest test_bot.py -v
	python test_bot.py

lint: ## Run linting checks
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=88 --statistics

format: ## Format code with black
	black .

clean: ## Clean up generated files
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/ dist/ .pytest_cache/ .coverage

docker-build: ## Build Docker image
	docker build -t xtreamly-telegram-bot .

docker-run: ## Run bot with Docker Compose
	docker-compose up -d

docker-stop: ## Stop Docker Compose services
	docker-compose down

docker-logs: ## View bot logs
	docker-compose logs -f bot

docker-shell: ## Access bot container shell
	docker-compose exec bot /bin/bash

k8s-deploy: ## Deploy to Kubernetes
	kubectl apply -f k8s/

k8s-delete: ## Delete Kubernetes deployment
	kubectl delete -f k8s/

k8s-logs: ## View Kubernetes pod logs
	kubectl logs -f deployment/xtreamly-telegram-bot

k8s-shell: ## Access Kubernetes pod shell
	kubectl exec -it deployment/xtreamly-telegram-bot -- /bin/bash

ci: test lint ## Run CI checks locally

dev: install ## Setup development environment
	@echo "Development environment ready!"
	@echo "Run 'make test' to test the bot"
	@echo "Run 'make docker-run' to start with Docker Compose"

prod: docker-build ## Build production image
	@echo "Production image built successfully!"
	@echo "Run 'make k8s-deploy' to deploy to Kubernetes"
