#!/bin/bash
# Script to copy HTML results to Windows for easy viewing

SESSION_DIR="quick_results/session_20250825_231041"
WINDOWS_DESKTOP="/mnt/c/Users/$USER/Desktop/chashka_results"

echo "Copying HTML charts to Windows Desktop..."

# Create directory on Windows Desktop
mkdir -p "$WINDOWS_DESKTOP"

# Copy all HTML files
cp "$SESSION_DIR"/*.html "$WINDOWS_DESKTOP/"

echo "✓ Charts copied to: $WINDOWS_DESKTOP"
echo "✓ Open Windows File Explorer and navigate to Desktop/chashka_results/"
echo "✓ Double-click any .html file to view in browser"

# List what was copied
echo ""
echo "Available charts:"
ls -la "$WINDOWS_DESKTOP"/*.html