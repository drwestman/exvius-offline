"""Read-only native fitted-image delivery; never load sources or resize on a GET."""
from contextlib import ExitStack
from typing import TypeGuard

from ios_server.banner_snapshots import owned_name
from ios_server.verified_blob import CHUNK, VerifiedBlobSource


def _is_verified_source(candidate: object) -> TypeGuard[VerifiedBlobSource]:
    return (
        candidate is not None
        and callable(getattr(candidate, 'verified_size', None))
        and callable(getattr(candidate, 'open_verified', None))
    )


def _summon_source(snapshot: object) -> VerifiedBlobSource | None:
    if hasattr(snapshot, 'summons'):
        candidate = snapshot.summons
    elif hasattr(snapshot, 'home'):
        return None
    else:
        candidate = snapshot
    return candidate if _is_verified_source(candidate) else None


def _home_source(snapshot: object) -> VerifiedBlobSource | None:
    candidate = getattr(snapshot, 'home', None)
    return candidate if _is_verified_source(candidate) else None


def _send_headers(handler, status: int, length: int) -> bool:
    handler.send_response(status)
    handler.send_header('Content-Type', 'image/png')
    handler.send_header('Content-Length', str(length))
    handler.send_header('Cache-Control', 'public, max-age=31536000, immutable' if status == 200 else 'no-store')
    handler.send_header('Connection', 'close')
    handler.end_headers()
    handler.close_connection = True
    return True


def _serve_verified(handler, source: VerifiedBlobSource | None, relative: str) -> bool:
    if source is None:
        return _send_headers(handler, 404, 0)
    if handler.command == 'HEAD':
        try:
            size = source.verified_size(relative)
        except (OSError, ValueError):
            return _send_headers(handler, 500, 0)
        return _send_headers(handler, 404 if size is None else 200, size or 0)
    with ExitStack() as stack:
        try:
            opened = stack.enter_context(source.open_verified(relative))
        except (OSError, ValueError):
            return _send_headers(handler, 500, 0)
        if opened is None:
            return _send_headers(handler, 404, 0)
        stream, size = opened
        _send_headers(handler, 200, size)
        remaining = size
        while remaining:
            block = stream.read(min(CHUNK, remaining))
            if not block:
                break
            handler.wfile.write(block)
            remaining -= len(block)
        return True


def serve(handler, snapshot: object, relative: str) -> bool:
    if snapshot is None or handler.command not in ('GET', 'HEAD'):
        return False
    if owned_name(relative) is not None:
        return _serve_verified(handler, _summon_source(snapshot), relative)
    from ios_server.home_banners import owns
    if getattr(snapshot, 'home', None) is None or not owns(relative):
        return False
    return _serve_verified(handler, _home_source(snapshot), relative)
