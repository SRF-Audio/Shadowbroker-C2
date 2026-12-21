import base64

import pytest

from services.sigint_bridge import MeshtasticBridge

TOPIC = "msh/EU_868/2/json/LongFast/!aabbccdd"


def _message(payload, **extra):
    return {"from": 0xAABBCCDD, "to": 0xFFFFFFFF, "payload": payload, **extra}


def _extract(data):
    return MeshtasticBridge()._extract_json_text_message(data, TOPIC)


def test_plain_text_passes_through():
    result = _extract(_message("hello mesh", type="text"))
    assert result["text"] == "hello mesh"


def test_long_single_word_is_not_mistaken_for_a_blob():
    result = _extract(_message("Internationalization", type="text"))
    assert result["text"] == "Internationalization"


def test_base64_encoded_text_is_decoded():
    encoded = base64.b64encode(b"Copy, direct connection").decode()
    assert _extract(_message(encoded))["text"] == "Copy, direct connection"


@pytest.mark.parametrize(
    "blob",
    [
        "DTwFAAASDwhlHSIiwkAlVjTSPSi8CgQ=",
        "DQAAWhcVAAAaDRimBCXAXMFqKAG4AQ==",
        base64.b64encode(bytes(range(0, 60))).decode(),
    ],
)
def test_binary_base64_payload_becomes_a_labelled_packet_row(blob):
    result = _extract(_message(blob))
    assert result["kind"] == "binary"
    assert result["text"] == "[non-text packet]"


@pytest.mark.parametrize("kind", ["telemetry", "position", "nodeinfo", "neighborinfo"])
def test_non_text_packet_types_are_labelled_by_type(kind):
    result = _extract(_message("looks like text", type=kind))
    assert result["kind"] == kind
    assert result["text"] == f"[{kind} packet]"


def test_text_messages_are_kind_text():
    assert _extract(_message("hello mesh", type="text"))["kind"] == "text"


def _bridge_with_packets():
    bridge = MeshtasticBridge()
    bridge.messages.clear()
    bridge.messages.appendleft({"from": "!a", "text": "hi", "kind": "text", "channel": "LongFast"})
    bridge.messages.appendleft(
        {"from": "!b", "text": "[telemetry packet]", "kind": "telemetry", "channel": "LongFast"}
    )
    bridge.messages.appendleft({"from": "!c", "text": "legacy", "channel": "LongFast"})
    return bridge


def test_messages_endpoint_can_hide_packets(monkeypatch):
    import asyncio

    from routers import mesh_public
    from services import sigint_bridge

    bridge = _bridge_with_packets()
    monkeypatch.setattr(sigint_bridge.sigint_grid, "mesh", bridge)
    call = mesh_public.mesh_messages.__wrapped__ if hasattr(mesh_public.mesh_messages, "__wrapped__") else mesh_public.mesh_messages
    with_packets = asyncio.run(call(None, include_packets=True))
    without = asyncio.run(call(None, include_packets=False))
    assert {m["from"] for m in with_packets} == {"!a", "!b", "!c"}
    assert {m["from"] for m in without} == {"!a", "!c"}
