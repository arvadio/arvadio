from fastapi import HTTPException

from .schema import Action, check_state, walk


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
        check_state(fields, event.payload, action)
    except (ValueError, TypeError, KeyError) as exc:
        raise HTTPException(422, "Check the selected action and field values.") from exc
    return item
