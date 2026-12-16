FROM public.ecr.aws/docker/library/python:3.12-slim-bookworm

RUN useradd --uid 1001 --no-create-home --shell /usr/sbin/nologin status

WORKDIR /app
COPY tooling/status/collect.py tooling/status/cluster.py tooling/status/gates.py tooling/status/table.py tooling/status/render.py tooling/status/snapshot.py tooling/status/server.py /app/tooling/status/
COPY tooling/ci/changed_paths.py tooling/ci/paths.json /app/tooling/ci/

USER 1001
EXPOSE 8080
ENTRYPOINT ["python3", "/app/tooling/status/server.py"]
