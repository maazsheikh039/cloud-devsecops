FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "pyjwt[crypto]==2.8.0" \
    && useradd -r -u 10001 -s /usr/sbin/nologin app
COPY app.py .
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["python", "app.py"]
