FROM python:3.12-slim-bookworm

# Chromium and the matching driver come from the same Debian repository,
# so their versions always agree.
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    CHROME_BIN=/usr/bin/chromium CHROMEDRIVER=/usr/bin/chromedriver
WORKDIR /tests

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY test_tasktrack.py .

CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/reports/report.xml", "test_tasktrack.py"]
