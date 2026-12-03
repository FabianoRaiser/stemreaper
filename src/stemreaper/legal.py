from __future__ import annotations

from urllib.parse import urlparse

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtu.be",
}

ATTESTATION = (
    "Confirmo que posso separar e usar este áudio: é gravação minha, "
    "domínio público, Creative Commons ou outra licença que permite isso. "
    "Não é fonograma comercial nem clipe oficial."
)


class RightsError(Exception):
    """O áudio pedido não passou na regra de uso do StemReaper."""


def require_attestation(attested: bool) -> None:
    if not attested:
        raise RightsError(
            "Marque a confirmação de direito de uso. O StemReaper só segue "
            "quando você afirma que o áudio é seu, está em domínio público, "
            "em Creative Commons ou tem outra licença que permite separar os stems."
        )


def assert_youtube_url(url: str) -> None:
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or host not in YOUTUBE_HOSTS:
        raise RightsError(
            "Cole um link público de um vídeo do YouTube. O StemReaper não "
            "baixa áudio de outros sites."
        )


def license_allows_reuse(license_name: str | None) -> bool:
    return "creative commons" in (license_name or "").lower()


def assert_youtube_license(info: dict) -> None:
    license_name = (info.get("license") or "").strip()
    title = (info.get("title") or "este vídeo").strip()
    if license_allows_reuse(license_name):
        return
    shown = license_name or "licença padrão do YouTube"
    raise RightsError(
        f"Não baixei “{title}”. A licença informada é “{shown}”. "
        "Do YouTube, o StemReaper só baixa vídeo em Creative Commons "
        "(reutilização permitida pelo autor). Fonograma comercial e clipe "
        "oficial ficam de fora. Se o áudio for seu ou você tiver a licença, "
        "use o arquivo local."
    )
