# Use the same base as the memory service, with PyPI CUDA wheels on Linux amd64.
FROM docker.io/library/python:3.13-slim-bookworm@sha256:4cea12ab7d78a3312c85f8cab19b6971d4fe9704da25443986c0bc20a6678850
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml ./
RUN python -c 'import tomllib; print(*tomllib.load(open("pyproject.toml","rb"))["project"]["dependencies"],sep="\n")' > requirements.txt \
    && pip install --no-cache-dir -r requirements.txt \
    && pip check \
    && python -c 'import torch, torchvision, einops; from transformers import AutoModelForImageTextToText, AutoProcessor; assert torch.version.cuda' \
    && useradd --create-home --uid 10003 runtime
COPY server.py /app/server.py
USER runtime
EXPOSE 8009
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8009", "--no-access-log", "--limit-concurrency", "4"]
