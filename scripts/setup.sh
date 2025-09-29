#!/bin/bash

echo "Setting up development environment..."

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip.exe install -r requirements-dev.txt

# Install AWS SAM CLI
pip.exe install aws-sam-cli

# Install AWS CLI if not present
if ! command -v aws &> /dev/null; then
    pip install awscli
fi

echo "Setup complete! Activate virtual environment with: source venv/bin/activate"