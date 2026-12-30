# SPDX-License-Identifier: AGPL-3.0-or-later
"""Strips secrets from settings data by reading the schema hints, never a hand-kept list."""

from __future__ import annotations

import copy

from .outputs import parseHeaders

dropped = object()


def headerNames(text: str) -> str:
    """Header lines with the values removed: one 'Name:' per line, in order."""
    return "\n".join(f"{name}:" for name in parseHeaders(text))


def resolveNode(node: dict, defs: dict) -> dict:
    ref = node.get("$ref")
    if not ref:
        return node
    return {**defs.get(ref.rsplit("/", 1)[-1], {}), **{k: v for k, v in node.items() if k != "$ref"}}


def isObjectNode(node: dict) -> bool:
    return "properties" in node or isinstance(node.get("additionalProperties"), dict)


def pickOption(value, options: list[dict], defs: dict) -> dict | None:
    """The anyOf branch that describes this value, or None when no branch does."""
    for option in options:
        resolved = resolveNode(option, defs)
        if isinstance(value, dict) and isObjectNode(resolved):
            return resolved
        if isinstance(value, list) and resolved.get("type") == "array":
            return resolved
    return None


def stripDict(value: dict, node: dict, defs: dict) -> dict:
    properties = node.get("properties", {})
    extra = node.get("additionalProperties")
    out = {}
    for key, item in value.items():
        child = properties.get(key, extra if isinstance(extra, dict) else None)
        result = item if child is None else stripNode(item, child, defs)
        if result is not dropped:
            out[key] = result
    return out


def stripNode(value, node: dict, defs: dict):
    """Returns the value without what the schema marks secret, or `dropped` when the node itself is secret."""
    if node.get("widget") == "secret":
        return dropped
    if node.get("secretPart") == "headerValues":
        return headerNames(value) if isinstance(value, str) else value
    node = resolveNode(node, defs)
    for part in node.get("allOf", []):
        value = stripNode(value, part, defs)
        if value is dropped:
            return dropped
    option = pickOption(value, node.get("anyOf", []), defs)
    if option is not None:
        return stripNode(value, option, defs)
    if isinstance(value, dict) and isObjectNode(node):
        return stripDict(value, node, defs)
    if isinstance(value, list) and "items" in node:
        kept = (stripNode(item, node["items"], defs) for item in value)
        return [item for item in kept if item is not dropped]
    return value


def withoutSecrets(data: dict, model) -> dict:
    """A stripped copy of `data`, shaped by `model` (a Pydantic model class). `data` is not changed."""
    schema = model.model_json_schema()
    return stripNode(copy.deepcopy(data), schema, schema.get("$defs", {}))
