#!/bin/bash
# Job Platform Setup Script

echo "🚀 Setting up Aaron's Job Platform..."

# Create necessary directories
mkdir -p logs data

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python version: $python_version"

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q fastapi uvicorn aiohttp aiofiles python-multipart

# Check for required environment variables
echo ""
echo "🔑 Checking environment variables..."

if [ -z "$FIRECRAWL_API_KEY" ]; then
    echo "⚠️  FIRECRAWL_API_KEY not set"
    echo "   Get your API key from: https://firecrawl.dev"
else
    echo "✓ FIRECRAWL_API_KEY is set"
fi

if [ -z "$EMAIL_PASSWORD" ]; then
    echo "⚠️  EMAIL_PASSWORD not set"
    echo "   This is needed to access aaron@aaronjones.tech emails"
else
    echo "✓ EMAIL_PASSWORD is set"
fi

if [ -z "$AIMFOX_API_KEY" ]; then
    echo "⚠️  AIMFOX_API_KEY not set (optional)"
    echo "   This is needed for Aimfox LinkedIn integration"
else
    echo "✓ AIMFOX_API_KEY is set"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "To start the platform:"
echo "  python3 server.py"
echo ""
echo "Then open: http://localhost:8080"
echo ""
echo "API documentation: http://localhost:8080/docs"