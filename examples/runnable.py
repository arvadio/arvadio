from langchain_core.runnables import RunnableLambda

import arvadio


def build():
    return RunnableLambda(lambda prompt: "Hello, " + prompt)


if __name__ == "__main__":
    arvadio.serve(agent=build())
