FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false STREAMLIT_SERVER_HEADLESS=true PORT=8501
RUN apt-get update && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-noto-core && rm -rf /var/lib/apt/lists/* && useradd -m -u 10001 analyst
WORKDIR /opt/wdk
COPY pyproject.toml LICENSE README.md ./
COPY src ./src
COPY app ./app
RUN python -m pip install --no-cache-dir ".[all]"
USER analyst
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=6s --start-period=20s CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/_stcore/health',timeout=4)"
CMD ["sh","-c","exec python -m streamlit run app/main.py --server.address=0.0.0.0 --server.port=$PORT --browser.gatherUsageStats=false"]
