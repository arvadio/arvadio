from fastapi import HTTPException

from .schema import Action, check_state, walk


def submitted_fields(tree, types, fields, payload):
    # Resolve forward references from visible controls only. A stale draft
    # value under a hidden ancestor cannot enable another control.
    visible = set()

    def visit(node):
        control = node.props.visible_if
        if control and (control not in visible or not payload.get(control)):
            return
        if node.id in fields:
            visible.add(node.id)
        if types[node.id] == "loan_calculator":
            visible.update(
                node.id + "_" + suffix for suffix in ("amount", "rate", "years")
            )
        for child in node.children:
            visit(child)

    for _ in range(len(fields) + 1):
        before = len(visible)
        visit(tree)
        if len(visible) == before:
            break
    return {k: v for k, v in fields.items() if k in visible}


def verify(row, event, registry):
    action = isinstance(event, Action)
    if registry.mode == "off" or not registry.permit(
        "ui:submit" if action else "ui:state"
    ):
        raise HTTPException(403, "Interaction unavailable.")
    item = next(
        (
            s
            for s in row.get("surfaces", [])
            if s["message_id"] == event.message_id
            and s["spec"]["id"] == event.component_id
        ),
        None,
    )
    if not item:
        raise HTTPException(404, "Component unavailable.")
    if row["status"] != "completed" or item["revision"] != event.revision:
        raise HTTPException(409, "Conversation changed. Reload before editing.")
    try:
        registry.check_component(item.get("component"))
        tree, fields = registry.parse(item["spec"], registry.allowed())
        if any(
            registry.aliases.get(n.type, {}).get("renderer", n.type)
            != item["types"].get(n.id)
            for n in walk(tree)
        ):
            raise ValueError("Renderer changed")
        if action and (tree.props.action != "submit" or event.confirmed is not True):
            raise ValueError("Disabled")
        if action:
            fields = submitted_fields(tree, item["types"], fields, event.payload)
        check_state(fields, event.payload, action)
    except (ValueError, TypeError, KeyError) as exc:
        raise HTTPException(422, "Check the selected action and field values.") from exc
    return item
