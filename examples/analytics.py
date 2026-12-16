"""An in-memory SQL report and an optional model-selected visualization."""

import os
import sqlite3

from langchain.chat_models import init_chat_model

import arvadio


def report(question: str) -> str:
    # A fixed, parameterized query. User messages never become SQL.
    region = "West" if "west" in question.lower() else "East"
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE sales(region, month, units)")
        db.executemany(
            "INSERT INTO sales VALUES(?,?,?)",
            [
                ("East", "2026-01", 31),
                ("East", "2026-02", 39),
                ("West", "2026-01", 22),
                ("West", "2026-02", 41),
            ],
        )
        rows = db.execute(
            "SELECT month,SUM(units) FROM sales WHERE region=? GROUP BY month ORDER BY month",
            (region,),
        ).fetchall()
        return f"**{region} sales**\n\n" + "\n".join(
            f"- {month}: {units} units" for month, units in rows
        )
    finally:
        db.close()


if __name__ == "__main__":
    arvadio.serve(
        report,
        title="Sales review",
        generative_ui="components",
        ui_model=init_chat_model(os.environ["CHAT_MODEL"]),
        suggestions=["Sales dashboard for East", "Chart West sales"],
    )
