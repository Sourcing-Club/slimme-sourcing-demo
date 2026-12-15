# Kev: het lokale beslismodel dat kandidaten op de eisen beoordeelt (backend/app/ai/kev.py).
# Bron: github.com/jaredpalmer/kev (Apache-2.0), vastgezet op tag kev-1.0. Er is geen officieel image.
# Draait op de cpu; met een videokaart gaat het veel sneller (zie de README van Kev).
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

# Tag kev-1.0 (commit 6b719c3c). Bij bijwerken: nieuwe commit invullen en de tests van de backend opnieuw draaien.
ARG KEV_COMMIT=6b719c3c3f367295f6ef336f4f751cf5ff970abc

RUN apt-get update \
    && apt-get install --yes --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home kev
USER kev
# Map voor het model alvast als gebruiker kev maken. Anders maakt Docker hem voor het volume aan als root
# en kan Kev het model niet downloaden (PermissionError).
RUN mkdir -p /home/kev/.cache/huggingface
WORKDIR /home/kev/app

RUN git init --quiet . \
    && git remote add origin https://github.com/jaredpalmer/kev.git \
    && git fetch --quiet --depth 1 origin "${KEV_COMMIT}" \
    && git checkout --quiet FETCH_HEAD \
    && uv sync --extra serve

# Het model (gewichten van Hugging Face) komt bij de eerste start in dit volume.
ENV HF_HOME=/home/kev/.cache/huggingface
EXPOSE 8009
ENTRYPOINT ["sh", "-c", "exec uv run --extra serve python -m kev.serve --run \"${KEV_RUN}\" --host 0.0.0.0 --port 8009"]
