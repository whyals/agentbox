FROM python:3.12-alpine@sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7 AS runner
COPY bootstrap.py /bootstrap.py
COPY --chmod=0555 entry.sh /runner
USER 65534:65534
ENTRYPOINT ["/runner"]

FROM docker:cli@sha256:7033d6e9290fd5ef08d3844decb87257ec87670a62865d5be57f8fa10bbb3a08 AS cli
FROM python:3.12-alpine@sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7 AS api
COPY --from=cli /usr/local/bin/docker /usr/local/bin/docker
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src /app/src
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python","-m","uvicorn","src.api:app","--host","0.0.0.0","--port","8080","--workers","1"]
