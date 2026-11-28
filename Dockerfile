FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 1000 b1 && mkdir /data && chown b1 /data
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .
USER b1
VOLUME /data
EXPOSE 5000
ENTRYPOINT ["b1", "--root", "/data"]
CMD ["serve", "--host", "0.0.0.0"]