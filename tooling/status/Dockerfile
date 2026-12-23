FROM public.ecr.aws/docker/library/python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

RUN useradd --uid 1001 --no-create-home --shell /usr/sbin/nologin status

WORKDIR /app
COPY tooling/status/collect.py tooling/status/cluster.py tooling/status/gates.py tooling/status/table.py tooling/status/render.py tooling/status/snapshot.py tooling/status/server.py tooling/status/project_sync.py /app/tooling/status/
COPY tooling/ci/changed_paths.py tooling/ci/paths.json /app/tooling/ci/
COPY tooling/upstream/clean_check.py tooling/upstream/fork_paths.txt /app/tooling/upstream/

USER 1001
EXPOSE 8080
ENTRYPOINT ["python3", "/app/tooling/status/server.py"]
