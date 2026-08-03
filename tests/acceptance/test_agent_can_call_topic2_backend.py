from packages.topic2_client import Topic2Client


def test_agent_can_call_topic2_backend(topic2_http):
    client = Topic2Client(client=topic2_http)
    assert client.health()["status"] == "ok"
    assert client.statistics()["experiment_count"] >= 18
