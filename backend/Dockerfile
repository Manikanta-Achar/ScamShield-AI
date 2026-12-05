FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
ARG INSTALL_AI=false
COPY requirements.txt requirements-ai.txt ./
RUN python -m pip install --no-cache-dir --upgrade 'pip>=26.2' \
    && if [ "$INSTALL_AI" = "true" ]; then pip install --no-cache-dir -r requirements-ai.txt; \
       else pip install --no-cache-dir -r requirements.txt; fi \
    && useradd --create-home --uid 10001 scamshield
COPY --chown=scamshield:scamshield app ./app
COPY --chown=scamshield:scamshield scripts/healthcheck.py ./healthcheck.py
USER scamshield
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python healthcheck.py
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-proxy-headers"]
