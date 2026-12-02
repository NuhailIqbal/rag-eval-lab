FROM python:3.12-slim
WORKDIR /app
COPY evaluate.py ./
COPY data/ ./data/
RUN chmod a+r evaluate.py data/*.json && chmod a+rx data
USER 65534:65534
ENTRYPOINT ["python", "evaluate.py", "--report", "/tmp/report.json"]
