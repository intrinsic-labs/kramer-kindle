# The sidecar that serves an app's static folder, or runs its Python helper, the way the
# Kindle does (its Alpine python3). Plain arm64 Python; the renderer joins its network.
FROM python:3.12-alpine
COPY entry.sh /emu/entry.sh
RUN chmod +x /emu/entry.sh
ENTRYPOINT ["/emu/entry.sh"]
