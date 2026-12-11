FROM python:3.11-slim
WORKDIR /glass
ENV PYTHONPATH=/glass/src PYTHONDONTWRITEBYTECODE=1
COPY src src
COPY tests tests
COPY examples examples
EXPOSE 24060
CMD ["python3", "-m", "glassdesk", "--log", "/workshop/reception.sqlite", "serve", "--host", "0.0.0.0", "--port", "24060"]
