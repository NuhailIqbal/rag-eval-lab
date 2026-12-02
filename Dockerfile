FROM python:3.12-slim
WORKDIR /app
COPY evaluate.py ./
COPY data/ ./data/
USER 65534:65534
ENTRYPOINT ["python", "evaluate.py", "--report", "/tmp/report.json"]
