"""PING command. Production nodes answer a traceroute; the example REPLY_APP module is not built in."""

import time
from collections.abc import Mapping

COMMAND_NAME = "PING"
COMMAND_HELP = "PING <node_id|shortname|nodenum> - Requests a traceroute echo and reports the response time"


def _route_suffix(server, decoded):
    traceroute = decoded.get("traceroute") if isinstance(decoded, Mapping) else None
    if not isinstance(traceroute, Mapping):
        return ""
    route = traceroute.get("route")
    if not isinstance(route, list) or not route:
        return " (direct)"
    return " via " + " > ".join(server.get_node_name(node) for node in route)


def execute(server, connection, nick, args):
    if len(args) != 1:
        connection.notice(nick, f"Usage: {COMMAND_HELP}")
        return
    target_spec = args[0]
    destination_id = server._find_node_id(target_spec)
    if destination_id is None:
        connection.notice(nick, f"Node '{target_spec}' was not found. Use NODES to list known nodes.")
        return
    started = time.monotonic()

    def on_response(packet):
        if not connection.connected:
            return
        decoded = packet.get("decoded", {}) if isinstance(packet, Mapping) else {}
        portnum = decoded.get("portnum") if isinstance(decoded, Mapping) else None
        elapsed_ms = (time.monotonic() - started) * 1000
        if portnum == "TRACEROUTE_APP":
            connection.notice(nick, f"PONG from {target_spec} in {elapsed_ms:.0f} ms{_route_suffix(server, decoded)}.")
            return
        routing = decoded.get("routing", {}) if isinstance(decoded, Mapping) else {}
        reason = routing.get("errorReason", "NO_RESPONSE") if isinstance(routing, Mapping) else "NO_RESPONSE"
        connection.notice(nick, f"Ping to {target_spec} failed: {reason}.")

    packet = server.send_mesh_ping(destination_id, on_response)
    packet_id = server.packet_id(packet)
    suffix = f" (packet {packet_id})" if packet_id is not None else ""
    connection.notice(nick, f"Ping queued for {target_spec}{suffix}.")
