FROM python:3.12-slim AS runner
COPY bootstrap.py /bootstrap.py
COPY --chmod=0555 entry.sh /runner
USER 65534:65534
ENTRYPOINT ["/runner"]

FROM docker:27-cli AS cli
FROM python:3.12-slim AS api
COPY --from=cli /usr/local/bin/docker /usr/local/bin/docker
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src /app/src
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python","-m","uvicorn","src.api:app","--host","0.0.0.0","--port","8080","--workers","1"]
