# OpenShift Deployment Configuration
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables for Flask
ENV FLASK_APP=app.py
ENV FLASK_RUN_HOST=0.0.0.0
ENV FLASK_RUN_PORT=8080
ENV PYTHONPATH=/app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directory for SQLite database
RUN mkdir -p /app/data && \
    chmod 777 /app/data

# Make startup script executable
RUN chmod +x /app/start.sh

# Create non-root user for OpenShift security
RUN useradd -m -u 1001 appuser && \
    chown -R appuser:appuser /app
USER 1001

# Expose port 8080 (OpenShift default)
EXPOSE 8080

# Health check using the new health endpoint
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Run the application using startup script
CMD ["./start.sh"]