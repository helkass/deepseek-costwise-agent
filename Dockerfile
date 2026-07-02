# Dockerfile - Build and run DeepSeek CostWise Agent in Docker

FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application package
COPY src/ src/

# Create directories for logs and data
RUN mkdir -p /app/logs /app/data

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV LOG_LEVEL=INFO

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/api/health || exit 1

# Expose port for API server
EXPOSE 5000

# Default command: Run API server with gunicorn (production)
CMD ["gunicorn", "src.wsgi:app", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-"]

# Alternative commands (uncomment in docker run or docker-compose):
# For interactive chat: python -m src.main
# For monitoring: python -m src.monitor --monitor
