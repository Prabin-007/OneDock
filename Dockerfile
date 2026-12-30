# Multi-stage build: the "after" image.
# Stage 1 (builder) installs dependencies. Stage 2 (runtime) keeps only the
# result, so compilers and pip caches never reach the final image.

# ---- Stage 1: builder -------------------------------------------------------
# Why alpine: the smallest base, and no known critical or high findings in the
# current scan (the Debian base had an unfixed perl issue). Alpine uses musl, not
# glibc, so packages must come as musllinux wheels, which this build checks.
FROM python:3.12-alpine AS builder

# Why WORKDIR: relative paths below resolve here, not at the filesystem root.
WORKDIR /build

# Why copy requirements.txt alone: Docker caches this layer. Source edits
# do not change it, so pip does not run again on a code-only change.
COPY requirements.txt .

# Why a venv at /venv: a self-contained folder of packages that is easy to
# copy into the runtime stage as one unit.
# Why --no-cache-dir: pip's download cache would only add size to the image.
RUN python -m venv /venv \
    && /venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- Stage 2: runtime -------------------------------------------------------
FROM python:3.12-alpine

# Why a non-root user: if the app is compromised, the attacker does not get root
# inside the container. Alpine uses adduser (not useradd); -D means no password.
RUN adduser -D app

WORKDIR /app

# Why /venv first on PATH: "uvicorn" and "python" then come from the venv.
ENV PATH="/venv/bin:$PATH"

# Why PYTHONUNBUFFERED: logs appear in "docker logs" right away instead of
# being held in a buffer.
ENV PYTHONUNBUFFERED=1

# Why copy only /venv from the builder: the build tools and pip cache stay behind.
COPY --from=builder /venv /venv

# Why copy src/ only and not ".": tests, docs and config stay out of the image.
# Secrets such as .env are never copied in.
COPY src/ ./src/

# Why USER after the copies: files are copied as root, then the app runs as "app".
USER app

# Documentation only. It does not publish the port. "ports:" in compose does that.
EXPOSE 8000

# Why this health check: Docker marks the container unhealthy if /health
# fails. The image has no curl, so Python does the HTTP request.
# A failed request raises an error, which gives a non-zero exit code.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=4)"]

# Why exec form (JSON array): uvicorn becomes PID 1 and receives stop signals
# directly, so "docker stop" is clean.
# Why --host 0.0.0.0: inside a container, 127.0.0.1 is not reachable from outside.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
