#!/bin/bash
# Build and Push RAG App to Docker Hub

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
DOCKERHUB_USERNAME="${DOCKERHUB_USERNAME:-your-dockerhub-username}"
IMAGE_NAME="rag-app"
VERSION="${1:-latest}"

echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}  RAG App - Docker Hub Build & Push   ${NC}"
echo -e "${GREEN}======================================${NC}"
echo ""

# Check if user is logged in to Docker Hub
echo -e "${YELLOW}Checking Docker Hub login status...${NC}"
if ! docker info | grep -q "Username"; then
    echo -e "${RED}Error: Not logged in to Docker Hub${NC}"
    echo -e "${YELLOW}Please run: docker login${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Logged in to Docker Hub${NC}"
echo ""

# Build the image
echo -e "${YELLOW}Building Docker image...${NC}"
echo -e "Image: ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:${VERSION}"
echo ""

docker build -t ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:${VERSION} .

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Build successful!${NC}"
else
    echo -e "${RED}✗ Build failed!${NC}"
    exit 1
fi
echo ""

# Tag as latest if VERSION is not latest
if [ "$VERSION" != "latest" ]; then
    echo -e "${YELLOW}Tagging as 'latest'...${NC}"
    docker tag ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:${VERSION} ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:latest
    echo -e "${GREEN}✓ Tagged as latest${NC}"
    echo ""
fi

# Push to Docker Hub
echo -e "${YELLOW}Pushing to Docker Hub...${NC}"
docker push ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:${VERSION}

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Push successful!${NC}"
else
    echo -e "${RED}✗ Push failed!${NC}"
    exit 1
fi
echo ""

# Also push latest if VERSION is not latest
if [ "$VERSION" != "latest" ]; then
    echo -e "${YELLOW}Pushing 'latest' tag...${NC}"
    docker push ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:latest
    echo -e "${GREEN}✓ Latest tag pushed${NC}"
    echo ""
fi

# Show image info
echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}  Build Complete!                     ${NC}"
echo -e "${GREEN}======================================${NC}"
echo ""
echo -e "${YELLOW}Docker Hub Image:${NC}"
echo -e "  ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:${VERSION}"
echo ""
echo -e "${YELLOW}Pull command:${NC}"
echo -e "  docker pull ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:${VERSION}"
echo ""
echo -e "${YELLOW}Run command:${NC}"
echo -e "  docker run -p 8001:8001 -p 8000:8000 \\"
echo -e "    -e GOOGLE_API_KEY=your_key \\"
echo -e "    ${DOCKERHUB_USERNAME}/${IMAGE_NAME}:${VERSION}"
echo ""
echo -e "${YELLOW}Or use docker-compose:${NC}"
echo -e "  Update docker-compose.standalone.yml"
echo -e "  Replace YOUR_USERNAME with ${DOCKERHUB_USERNAME}"
echo -e "  Run: docker-compose -f docker-compose.standalone.yml up -d"
echo ""
