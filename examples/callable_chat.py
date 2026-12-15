from langchain_core.callbacks.manager import dispatch_custom_event

import arvadio


def count(text: str) -> str:
    dispatch_custom_event("arvadio_status", "Counting characters")
    return f"{len(text)} characters"


if __name__ == "__main__":
    arvadio.serve(agent=count, allow_regenerate=True)
