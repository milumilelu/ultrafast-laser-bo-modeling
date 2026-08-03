"""Topic3 calls Topic2 exclusively through the HTTP client."""

from packages.topic2_client import Topic2Client


def topic2_client(base_url: str = "http://127.0.0.1:8002") -> Topic2Client:
    return Topic2Client(base_url)
