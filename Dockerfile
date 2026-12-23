FROM python:3.15-slim@sha256:614f36057c9e5cc2d5e0f537d9e6986170e27bc010d05aefe969ab3e11da9f5f
WORKDIR /app
COPY pyproject.toml MANIFEST.in README.md NOTICE LICENSE THIRD_PARTY_NOTICES.md CHANGELOG.md CONTRIBUTING.md ./
COPY src src
COPY examples/company/service.py service.py
COPY deploy/runtime.txt runtime.txt
RUN --mount=type=secret,id=ca,target=/tmp/ca.pem if [ -f /tmp/ca.pem ]; then export PIP_CERT=/tmp/ca.pem; fi; pip install --no-cache-dir -r runtime.txt && pip install --no-cache-dir --no-deps . && pip check && mkdir /data && chown 10001:10001 /data
RUN chmod 644 service.py
USER 10001:10001
ENV DATA_ROOT=/data
EXPOSE 8501
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8501/assistant/ready',timeout=3)"
CMD ["uvicorn","service:factory","--factory","--host","0.0.0.0","--port","8501","--timeout-graceful-shutdown","15"]
