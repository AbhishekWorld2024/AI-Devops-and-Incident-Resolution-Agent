FROM python:3.12-slim
WORKDIR /agent
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chmod=755 kubectl /usr/local/bin/kubectl
ENV PYTHONDONTWRITEBYTECODE=1 MODE=kind OLLAMA_MODEL=qwen2.5:1.5b
USER 65532
CMD ["python","-u","/agent/src/monitor.py"]
