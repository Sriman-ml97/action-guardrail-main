#!/usr/bin/env bash
set -e

# Change directory to deploy/
cd "$(dirname "$0")"

mkdir -p bin
BIN_DIR="$(pwd)/bin"

echo "=================================================="
echo "🛠️ Installing Standalone AWS CLI & Terraform Locally"
echo "=================================================="

# 1. Download and install Terraform
echo "Downloading Terraform 1.9.3..."
curl -sLO "https://releases.hashicorp.com/terraform/1.9.3/terraform_1.9.3_linux_amd64.zip"
echo "Extracting Terraform..."
unzip -o "terraform_1.9.3_linux_amd64.zip" -d "$BIN_DIR"
rm "terraform_1.9.3_linux_amd64.zip"

# 2. Download and install AWS CLI v2
echo "Downloading AWS CLI v2..."
curl -sL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
echo "Extracting AWS CLI..."
unzip -q -o "awscliv2.zip"
echo "Installing AWS CLI locally..."
./aws/install -i "$BIN_DIR/aws-cli-install" -b "$BIN_DIR" --update
rm -rf aws awscliv2.zip

echo "=================================================="
echo "✅ Standalone tools installed in $BIN_DIR"
"$BIN_DIR/terraform" --version
"$BIN_DIR/aws" --version
echo "=================================================="
