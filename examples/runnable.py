from langchain_core.runnables import RunnableLambda

import claris


def build():
    return RunnableLambda(lambda prompt: "Hello, " + prompt)


if __name__ == "__main__":
    claris.serve(agent=build())
