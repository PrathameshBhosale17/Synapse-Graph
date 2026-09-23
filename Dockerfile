FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SYNAPSE_STATE=/state \
    PYTHONPATH=/app/src:/app HOME=/home/synapse
WORKDIR /app
COPY deploy/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt && pip check \
    && useradd --create-home --uid 10001 synapse \
    && mkdir /state && chown synapse:synapse /state
COPY synapse_graph/ ./synapse_graph/
COPY src/synapse/ ./src/synapse/
USER 10001
EXPOSE 8010
HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8010/health', timeout=3).read()"
CMD ["python", "-m", "synapse.mcp.container"]
