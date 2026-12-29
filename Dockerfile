FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000 DATABASE_PATH=/data/planner.sqlite
WORKDIR /app
RUN mkdir -p /data && useradd --create-home planner && chown planner:planner /data
COPY app ./app
USER planner
EXPOSE 8000
CMD ["python", "-m", "app.server"]
