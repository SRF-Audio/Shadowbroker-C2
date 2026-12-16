FROM python:3.12-slim-bookworm

RUN useradd --uid 1001 --no-create-home --shell /usr/sbin/nologin status

WORKDIR /app
COPY tooling/status/collect.py tooling/status/cluster.py tooling/status/gates.py tooling/status/table.py tooling/status/render.py tooling/status/snapshot.py tooling/status/server.py ./
COPY tooling/ci/changed_paths.py /tooling/ci/changed_paths.py
COPY tooling/ci/paths.json /tooling/ci/paths.json

USER 1001
EXPOSE 8080
ENTRYPOINT ["python3", "/app/server.py"]
