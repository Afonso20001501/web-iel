"""Extrai o identificador de um vídeo/transmissão a partir de um link do YouTube."""
import re
from urllib.parse import parse_qs, urlparse

_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
_HOSTS = {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com',
          'youtube-nocookie.com', 'www.youtube-nocookie.com', 'youtu.be', 'www.youtu.be'}


def extrair_video_id(texto):
    """Aceita watch?v=, youtu.be/, /live/, /embed/, /shorts/ ou o próprio ID. Devolve '' se inválido."""
    texto = (texto or '').strip()
    if _ID.match(texto):
        return texto
    if '://' not in texto:
        texto = 'https://' + texto
    try:
        u = urlparse(texto)
    except ValueError:
        return ''
    if (u.hostname or '').lower() not in _HOSTS:
        return ''
    if u.hostname.lower().endswith('youtu.be'):
        cand = u.path.strip('/').split('/')[0]
    else:
        partes = [p for p in u.path.split('/') if p]
        if partes and partes[0] in ('live', 'embed', 'shorts', 'v') and len(partes) > 1:
            cand = partes[1]
        else:
            cand = (parse_qs(u.query).get('v') or [''])[0]
    return cand if _ID.match(cand) else ''
