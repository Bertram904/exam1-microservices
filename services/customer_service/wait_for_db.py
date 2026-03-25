import os
import time

import django


def wait_for_connection(settings_module: str, alias: str = "default", timeout_seconds: int = 60):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)
    django.setup()

    from django.db import connections

    start = time.time()
    last_exc = None
    while time.time() - start < timeout_seconds:
        try:
            connections[alias].ensure_connection()
            return
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            time.sleep(2)

    raise RuntimeError(f"DB not ready after {timeout_seconds}s. Last error: {last_exc}")


if __name__ == "__main__":
    wait_for_connection("customer_service.settings")

