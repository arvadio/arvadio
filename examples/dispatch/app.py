from main import app

import arvadio

arvadio.serve(
    app,
    title="Dispatch",
    description="Check a shipment using the order ID on your receipt.",
    placeholder="Where is my order?",
    suggestions=["Track A104", "Find B225", "Check C310"],
)
