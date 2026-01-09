@echo off
REM DevHire Deployment Script for Windows
REM Usage: deploy.bat [command]

setlocal EnableDelayedExpansion

set COMPOSE_FILE=docker-compose.prod.yml
set ENV_FILE=.env

if "%1"=="" goto help
if "%1"=="help" goto help
if "%1"=="build" goto build
if "%1"=="up" goto up
if "%1"=="down" goto down
if "%1"=="restart" goto restart
if "%1"=="logs" goto logs
if "%1"=="migrate" goto migrate
if "%1"=="collectstatic" goto collectstatic
if "%1"=="createsuperuser" goto createsuperuser
if "%1"=="shell" goto shell
if "%1"=="status" goto status
if "%1"=="clean" goto clean
if "%1"=="deploy" goto deploy
goto unknown

:check_env
if not exist %ENV_FILE% (
    echo Error: .env file not found!
    echo Please copy .env.production to .env and update with your values:
    echo   copy .env.production .env
    exit /b 1
)
exit /b 0

:build
echo Building containers...
docker compose -f %COMPOSE_FILE% build --no-cache
goto end

:up
call :check_env
if errorlevel 1 exit /b 1
echo Starting services...
docker compose -f %COMPOSE_FILE% up -d
echo.
echo Services started successfully!
echo.
echo Application is available at:
echo   - Frontend: http://localhost
echo   - API: http://localhost/api/
echo   - Admin: http://localhost/admin/
goto end

:down
echo Stopping services...
docker compose -f %COMPOSE_FILE% down
echo Services stopped.
goto end

:restart
call :down
call :up
goto end

:logs
docker compose -f %COMPOSE_FILE% logs -f %2
goto end

:migrate
echo Running migrations...
docker compose -f %COMPOSE_FILE% exec web python manage.py migrate
echo Migrations completed.
goto end

:collectstatic
echo Collecting static files...
docker compose -f %COMPOSE_FILE% exec web python manage.py collectstatic --noinput
echo Static files collected.
goto end

:createsuperuser
echo Creating superuser...
docker compose -f %COMPOSE_FILE% exec web python manage.py createsuperuser
goto end

:shell
docker compose -f %COMPOSE_FILE% exec web python manage.py shell
goto end

:status
echo Service Status:
docker compose -f %COMPOSE_FILE% ps
goto end

:clean
echo WARNING: This will remove all containers, volumes, and images!
set /p confirm="Are you sure? (y/N) "
if /i "%confirm%"=="y" (
    docker compose -f %COMPOSE_FILE% down -v --rmi all
    echo Cleanup completed.
) else (
    echo Cancelled.
)
goto end

:deploy
call :check_env
if errorlevel 1 exit /b 1
echo Starting full deployment...
call :build
call :up
echo Waiting for database to be ready...
timeout /t 10 /nobreak > nul
call :migrate
call :collectstatic
echo Deployment completed successfully!
goto end

:help
echo DevHire Deployment Script
echo.
echo Usage: deploy.bat [command]
echo.
echo Commands:
echo   build          Build all containers
echo   up             Start all services
echo   down           Stop all services
echo   restart        Restart all services
echo   logs [service] View logs (optionally for specific service)
echo   migrate        Run database migrations
echo   collectstatic  Collect Django static files
echo   createsuperuser Create Django admin user
echo   shell          Open Django shell
echo   status         View service status
echo   clean          Remove all containers and volumes
echo   deploy         Full deployment (build, up, migrate, collectstatic)
echo   help           Show this help message
goto end

:unknown
echo Unknown command: %1
goto help

:end
endlocal
