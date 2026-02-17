@echo off
REM Build and Push RAG App to Docker Hub (Windows)

setlocal EnableDelayedExpansion

REM Configuration
set DOCKERHUB_USERNAME=%DOCKERHUB_USERNAME%
if "%DOCKERHUB_USERNAME%"=="" set DOCKERHUB_USERNAME=your-dockerhub-username
set IMAGE_NAME=rag-app
set VERSION=%1
if "%VERSION%"=="" set VERSION=latest

echo ======================================
echo   RAG App - Docker Hub Build & Push
echo ======================================
echo.

REM Check Docker is running
docker info >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Docker is not running!
    echo Please start Docker Desktop and try again.
    exit /b 1
)
echo [OK] Docker is running
echo.

REM Build the image
echo Building Docker image...
echo Image: %DOCKERHUB_USERNAME%/%IMAGE_NAME%:%VERSION%
echo.

docker build -t %DOCKERHUB_USERNAME%/%IMAGE_NAME%:%VERSION% .

if %ERRORLEVEL% equ 0 (
    echo [OK] Build successful!
) else (
    echo [ERROR] Build failed!
    exit /b 1
)
echo.

REM Push to Docker Hub
echo Pushing to Docker Hub...
docker push %DOCKERHUB_USERNAME%/%IMAGE_NAME%:%VERSION%

if %ERRORLEVEL% equ 0 (
    echo [OK] Push successful!
) else (
    echo [ERROR] Push failed!
    exit /b 1
)
echo.

echo ======================================
echo   Build Complete!
echo ======================================
echo.
echo Docker Hub Image:
echo   %DOCKERHUB_USERNAME%/%IMAGE_NAME%:%VERSION%
echo.
echo Pull command:
echo   docker pull %DOCKERHUB_USERNAME%/%IMAGE_NAME%:%VERSION%
echo.
echo Run command:
echo   docker run -p 8001:8001 -p 8000:8000 -e GOOGLE_API_KEY=your_key %DOCKERHUB_USERNAME%/%IMAGE_NAME%:%VERSION%
echo.
echo Or use docker-compose:
echo   Update docker-compose.standalone.yml
echo   Replace YOUR_USERNAME with %DOCKERHUB_USERNAME%
echo   Run: docker-compose -f docker-compose.standalone.yml up -d
echo.

endlocal
