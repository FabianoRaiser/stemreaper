FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

USER root
# A imagem base traz um repositório do Yarn com chave vencida.
# O StemReaper não usa Yarn; sem remover a lista, o apt recusa o update.
RUN rm -f /etc/apt/sources.list.d/yarn.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
USER vscode
