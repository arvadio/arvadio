from langchain_core.callbacks.manager import dispatch_custom_event

import claris


def count(text: str) -> str:
    dispatch_custom_event("claris_status", "Counting characters")
    return f"{len(text)} characters"


if __name__ == "__main__":
    claris.serve(agent=count, allow_regenerate=True)
