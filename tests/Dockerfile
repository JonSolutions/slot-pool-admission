FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

RUN useradd --create-home --shell /usr/sbin/nologin --uid 10001 solver

# the package as the candidate is expected to leave it, minus engine.py --
# that one file arrives later as the collected artifact, mounted at
# /app/slotpool/engine.py.
RUN mkdir -p /app/slotpool
COPY pkg/slotpool/model.py /app/slotpool/model.py
COPY pkg/slotpool/cli.py /app/slotpool/cli.py
COPY pkg/slotpool/__init__.py /app/slotpool/__init__.py
COPY pkg/slotpool/__main__.py /app/slotpool/__main__.py

COPY . /tests/
RUN chown -R root:root /tests && chmod -R 700 /tests

WORKDIR /tests
