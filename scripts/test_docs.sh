#!/bin/bash
set -e

# Create a Python virtual environment if it doesn't exist
if [ ! -d "docs_venv" ]; then
    python3 -m venv docs_venv
    source docs_venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements-docs.txt
else
    source docs_venv/bin/activate
fi

# Lint markdown files
echo "🔍 Linting markdown files..."
markdownlint '**/*.md' --ignore node_modules

# Build the documentation
echo "📚 Building documentation..."
mkdocs build --strict --site-dir ./site

echo "✅ Documentation built successfully! You can view it by running 'mkdocs serve'"

# Optional: Serve the documentation locally
echo "🌐 Starting local server on http://127.0.0.1:8000/"
mkdocs serve
