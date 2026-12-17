FROM python:3.11-slim
RUN pip install --no-cache-dir polars==1.35.2 deltalake==1.7.0 pyarrow==26.0.1
WORKDIR /lab
CMD ["python","verify.py"]
