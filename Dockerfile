# 1. Use a lightweight Python Linux image
FROM python:3.11-slim

# 2. Install System Dependencies (FFmpeg is crucial here!)
# We also install git because some AI libs need it.
RUN apt-get update && apt-get install -y \
    ffmpeg \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 3. Set the working directory inside the container
WORKDIR /app

# 4. Install PyTorch (GPU Version - CUDA 12.1)
# We add --default-timeout=1000 to prevent connection errors on slow networks
# We force version 2.4.1 to prevent the 'torchcodec' crash
RUN pip install --default-timeout=1000 "torch==2.4.1" "torchaudio==2.4.1" --index-url https://download.pytorch.org/whl/cu121
# 5. Install Demucs separately (to ensure it uses the CPU torch)
RUN pip install demucs

# 6. Copy requirements and install the rest of the libraries
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 7. Copy your source code into the container
COPY . .

# 8. Expose the port Streamlit runs on
EXPOSE 8501

# 9. The command to run when the container starts
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
