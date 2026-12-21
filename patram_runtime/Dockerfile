# Build on an authorized NVIDIA GPU host. Do not deploy this image on a general
# Render web/worker instance: Patram 1.5 BF16 needs roughly 20 GB+ VRAM.
FROM pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime

WORKDIR /app
RUN pip install --no-cache-dir "fastapi>=0.115,<1" "uvicorn>=0.30,<1" "transformers>=4.48,<6" "accelerate>=1,<2" "pillow>=10,<14" "huggingface-hub>=0.27,<2"

COPY server.py /app/server.py
ENV PYTHONUNBUFFERED=1
EXPOSE 8009
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8009", "--no-access-log"]
