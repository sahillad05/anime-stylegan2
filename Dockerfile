FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    ninja-build \
    build-essential \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

# Create user to run the app as non-root (Required for Hugging Face Spaces)
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

WORKDIR $HOME/app

# Copy requirement.txt and install Python dependencies
COPY --chown=user requirement.txt .
RUN pip install --no-cache-dir -r requirement.txt

# Copy all project files into the image
COPY --chown=user . .

# Expose Hugging Face default port
EXPOSE 7860

# Run FastAPI backend via Uvicorn on port 7860
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "7860"]
