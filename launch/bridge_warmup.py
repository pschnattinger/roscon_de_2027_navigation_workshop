#!/usr/bin/env python3
"""Warm up foxglove_bridge so Lichtblick's first connection gets latched topics.

With foxglove_bridge 3.7, the first client that connects to a freshly started
bridge misses the latched (transient local) messages on /tf_static: Lichtblick
then shows no laser scan and no robot until the page is reloaded. A second
connection gets them. This script makes that first connection: it waits until
the bridge advertises the latched topics, subscribes for a moment and leaves.
"""

import json
import sys
import time

from websockets.sync.client import connect

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8765"
LATCHED_TOPICS = {"/tf_static", "/robot_description"}
TIMEOUT_S = 180.0


def warm_up() -> bool:
    """Subscribe to the latched topics once. Returns False if not advertised yet."""
    with connect(URL, subprotocols=["foxglove.sdk.v1"], open_timeout=5) as ws:
        channels = {}
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            try:
                msg = ws.recv(timeout=0.5)
            except TimeoutError:
                continue
            if isinstance(msg, str):
                data = json.loads(msg)
                if data.get("op") == "advertise":
                    for channel in data["channels"]:
                        if channel["topic"] in LATCHED_TOPICS:
                            channels[channel["topic"]] = channel["id"]
        if "/tf_static" not in channels:
            return False
        subscriptions = [
            {"id": i, "channelId": c} for i, c in enumerate(channels.values())
        ]
        ws.send(json.dumps({"op": "subscribe", "subscriptions": subscriptions}))
        time.sleep(2.0)
        return True


def main() -> None:
    start = time.monotonic()
    while time.monotonic() - start < TIMEOUT_S:
        try:
            if warm_up():
                print(
                    "foxglove_bridge warmed up: Lichtblick gets the static transforms"
                )
                return
        except OSError:
            pass  # bridge not listening yet
        time.sleep(2.0)
    print(
        "foxglove_bridge warm-up timed out; reload Lichtblick if the robot is missing"
    )


if __name__ == "__main__":
    main()
