#!/bin/bash

# OpenShift startup script for Time Simulation System

echo "🚀 Starting Time Simulation System for OpenShift..."

# Environment validation
echo "📋 Environment Configuration:"
echo "  FLASK_APP: ${FLASK_APP}"
echo "  FLASK_RUN_HOST: ${FLASK_RUN_HOST}"
echo "  FLASK_RUN_PORT: ${FLASK_RUN_PORT}"
echo "  DATA_DIR: ${DATA_DIR}"
echo "  FLASK_DEBUG: ${FLASK_DEBUG}"

# Create data directory if it doesn't exist
if [ ! -d "${DATA_DIR:-/app/data}" ]; then
    echo "📁 Creating data directory: ${DATA_DIR:-/app/data}"
    mkdir -p "${DATA_DIR:-/app/data}"
fi

# Set proper permissions for OpenShift
echo "🔒 Setting permissions..."
chmod 755 "${DATA_DIR:-/app/data}"

# Database initialization check
DATABASE_FILE="${DATA_DIR:-/app/data}/time_management.db"
if [ ! -f "$DATABASE_FILE" ]; then
    echo "🗄️  Database not found, will be created on first run"
else
    echo "🗄️  Database exists: $DATABASE_FILE"
    echo "   Size: $(du -h "$DATABASE_FILE" | cut -f1)"
fi

# Start the application
echo "🌐 Starting Flask application..."
exec python app.py