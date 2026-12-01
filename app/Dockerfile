FROM python:3.10-slim
WORKDIR /code
COPY app/requirements-docker.txt app/requirements-docker.txt
RUN pip install --no-cache-dir -r app/requirements-docker.txt
COPY src/features.py src/features.py
COPY app app
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]