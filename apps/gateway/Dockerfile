FROM python:3.13-slim
WORKDIR /opt/millos-edge
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --system --uid 10001 --home-dir /var/lib/millos-edge edge && mkdir -p /var/lib/millos-edge && chown edge:edge /var/lib/millos-edge
USER edge
VOLUME ["/var/lib/millos-edge"]
ENTRYPOINT ["millos-gateway"]
CMD ["--config", "/etc/millos-edge/config.json"]
