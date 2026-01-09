#!/bin/bash

# DevHire Deployment Script
# Usage: ./deploy.sh [command]
# Commands: build, up, down, restart, logs, migrate, shell, clean

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.prod.yml"
ENV_FILE=".env"

# Check if .env file exists
check_env() {
    if [ ! -f "$ENV_FILE" ]; then
        echo -e "${RED}Error: .env file not found!${NC}"
        echo "Please copy .env.production to .env and update with your values:"
        echo "  cp .env.production .env"
        exit 1
    fi
}

# Build all containers
build() {
    echo -e "${GREEN}Building containers...${NC}"
    docker compose -f $COMPOSE_FILE build --no-cache
}

# Start all services
up() {
    check_env
    echo -e "${GREEN}Starting services...${NC}"
    docker compose -f $COMPOSE_FILE up -d
    echo -e "${GREEN}Services started successfully!${NC}"
    echo ""
    echo "Application is available at:"
    echo "  - Frontend: http://localhost"
    echo "  - API: http://localhost/api/"
    echo "  - Admin: http://localhost/admin/"
}

# Stop all services
down() {
    echo -e "${YELLOW}Stopping services...${NC}"
    docker compose -f $COMPOSE_FILE down
    echo -e "${GREEN}Services stopped.${NC}"
}

# Restart all services
restart() {
    down
    up
}

# View logs
logs() {
    docker compose -f $COMPOSE_FILE logs -f "$@"
}

# Run Django migrations
migrate() {
    echo -e "${GREEN}Running migrations...${NC}"
    docker compose -f $COMPOSE_FILE exec web python manage.py migrate
    echo -e "${GREEN}Migrations completed.${NC}"
}

# Collect static files
collectstatic() {
    echo -e "${GREEN}Collecting static files...${NC}"
    docker compose -f $COMPOSE_FILE exec web python manage.py collectstatic --noinput
    echo -e "${GREEN}Static files collected.${NC}"
}

# Create superuser
createsuperuser() {
    echo -e "${GREEN}Creating superuser...${NC}"
    docker compose -f $COMPOSE_FILE exec web python manage.py createsuperuser
}

# Open Django shell
shell() {
    docker compose -f $COMPOSE_FILE exec web python manage.py shell
}

# Open bash shell in web container
bash_shell() {
    docker compose -f $COMPOSE_FILE exec web bash
}

# View service status
status() {
    echo -e "${GREEN}Service Status:${NC}"
    docker compose -f $COMPOSE_FILE ps
}

# Clean up volumes and images
clean() {
    echo -e "${YELLOW}WARNING: This will remove all containers, volumes, and images!${NC}"
    read -p "Are you sure? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker compose -f $COMPOSE_FILE down -v --rmi all
        echo -e "${GREEN}Cleanup completed.${NC}"
    else
        echo "Cancelled."
    fi
}

# Full deployment: build, start, migrate, collect static
deploy() {
    check_env
    echo -e "${GREEN}Starting full deployment...${NC}"
    build
    up
    echo -e "${YELLOW}Waiting for database to be ready...${NC}"
    sleep 10
    migrate
    collectstatic
    echo -e "${GREEN}Deployment completed successfully!${NC}"
}

# Show help
show_help() {
    echo "DevHire Deployment Script"
    echo ""
    echo "Usage: ./deploy.sh [command]"
    echo ""
    echo "Commands:"
    echo "  build          Build all containers"
    echo "  up             Start all services"
    echo "  down           Stop all services"
    echo "  restart        Restart all services"
    echo "  logs [service] View logs (optionally for specific service)"
    echo "  migrate        Run database migrations"
    echo "  collectstatic  Collect Django static files"
    echo "  createsuperuser Create Django admin user"
    echo "  shell          Open Django shell"
    echo "  bash           Open bash shell in web container"
    echo "  status         View service status"
    echo "  clean          Remove all containers and volumes"
    echo "  deploy         Full deployment (build, up, migrate, collectstatic)"
    echo "  help           Show this help message"
}

# Main command handler
case "${1:-help}" in
    build)
        build
        ;;
    up)
        up
        ;;
    down)
        down
        ;;
    restart)
        restart
        ;;
    logs)
        shift
        logs "$@"
        ;;
    migrate)
        migrate
        ;;
    collectstatic)
        collectstatic
        ;;
    createsuperuser)
        createsuperuser
        ;;
    shell)
        shell
        ;;
    bash)
        bash_shell
        ;;
    status)
        status
        ;;
    clean)
        clean
        ;;
    deploy)
        deploy
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo -e "${RED}Unknown command: $1${NC}"
        show_help
        exit 1
        ;;
esac
