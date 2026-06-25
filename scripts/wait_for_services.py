import os
import socket
import time


def wait_for(host: str, port: int, timeout: int = 120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=3):
                return
        except OSError:
            time.sleep(2)
    raise TimeoutError(f"Timed out waiting for {host}:{port}")


def main():
    services = os.getenv("WAIT_FOR_SERVICES", "")
    for service in [item.strip() for item in services.split(",") if item.strip()]:
        host, port = service.split(":")
        wait_for(host, int(port))


if __name__ == "__main__":
    main()
