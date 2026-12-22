"""Start the server:  python -m server   (Railway sets $PORT).

Tuned for Railway's free plan: one small process (~50 MB RAM), no access log spam.
"""
import os
import sys

import uvicorn


def limit_malloc_arenas():
    """glibc can give every thread its own memory arena; two are plenty for this server.

    Same effect as setting MALLOC_ARENA_MAX=2, without having to configure Railway.
    """
    if not sys.platform.startswith("linux"):
        return
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").mallopt(-8, 2)       # -8 = M_ARENA_MAX
    except (OSError, AttributeError):
        pass                                          # not glibc (e.g. musl): nothing to do


def main():
    limit_malloc_arenas()
    uvicorn.run(
        "server.app:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
        workers=1,
        proxy_headers=True,
        forwarded_allow_ips="*",
        access_log=False,
        limit_concurrency=200,
        timeout_keep_alive=5,
    )


if __name__ == "__main__":
    main()
