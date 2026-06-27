"""Run the API with `python -m seo_auditor.api` (development server)."""

from __future__ import annotations

import os


def main() -> None:
    import uvicorn

    uvicorn.run(
        "seo_auditor.api.app:app",
        host=os.environ.get("SEO_API_HOST", "127.0.0.1"),
        port=int(os.environ.get("SEO_API_PORT", "8000")),
        reload=bool(os.environ.get("SEO_API_RELOAD")),
    )


if __name__ == "__main__":
    main()
