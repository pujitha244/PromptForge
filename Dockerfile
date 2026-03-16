FROM python:3.11-slim

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install Git (needed for some dependencies)
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all project files including start.sh and application code
COPY . .

# Make sure start.sh is executable
RUN chmod +x /app/start.sh

# Expose ports for API and Streamlit UI
EXPOSE 8000 8501

# Use ENTRYPOINT to run your start.sh script, CMD provides default argument
ENTRYPOINT ["./start.sh"]
CMD ["streamlit"]
