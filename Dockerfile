FROM python:3.11-slim
RUN pip install --no-cache-dir polars==1.35.2
WORKDIR /lab
CMD ["python","audit.py"]
