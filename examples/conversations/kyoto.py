"""A local itinerary with two plans. Times are illustrative."""

import re

import arvadio


def plan(message: str):
    text = message.lower()
    if re.search(r"\brain", text) or "indoor" in text:
        return (
            "**Rain plan · Stay near Kyoto Station**\n\n"
            "Swap the garden for the Kyoto Railway Museum. Allow 90 minutes inside, "
            "then take the train back from Umekoji-Kyotonishi. Check opening days first.\n\n"
            "Keep lunch at the station so you can collect your bags by **1:15 pm**."
        )
    if "kyoto" in text or "garden" in text:
        return (
            "I’d keep the morning close to **Kyoto Station**. You can fit in a garden "
            "and lunch without rushing back across town.\n\n"
            "| Time | Plan |\n|---|---|\n"
            "| 10:00 | Leave bags in a station locker |\n"
            "| 10:30 | Walk around Shōsei-en Garden |\n"
            "| 12:00 | Head back for ramen at the station |\n"
            "| 13:15 | Collect bags, find your platform |\n\n"
            "That leaves 45 minutes before your 2 pm train."
        )
    return "Try the Kyoto morning plan or ask about rain."


if __name__ == "__main__":
    arvadio.serve(
        plan,
        title="Kyoto day planner",
        description="Plan a short stop in Kyoto · Sample itinerary",
        suggestions=[
            "I have four hours in Kyoto before my 2 pm train. Can I fit in a garden and lunch?",
            "What if it rains?",
        ],
        share=False,
    )
