from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()



def pick_llm(level: str):
    """
    Picks the appropriate LLM based on the level of the question.

    Args:
        level (str): The level of the question, can be "low", "medium", or "high".

    Returns:
        ChatOpenAI: The LLM instance to be used.
    """
    if level.lower() == "low":
        llm = ChatGroq(model_name = "llama-3.3-70b-versatile", temperature = 0)
    elif level.lower() == "medium":
        llm = ChatGroq(model_name = "openai/gpt-oss-20b", temperature = 0)
    elif level.lower() == "high":
        llm = ChatGroq(model_name = "openai/gpt-oss-120b", temperature = 0)
    else:
        raise ValueError(f"Unsupported level: {level}")

    return llm


if __name__ == "__main__":
    llm_obj = pick_llm("medium")
    print(llm_obj.invoke("what is the capital of india"))
