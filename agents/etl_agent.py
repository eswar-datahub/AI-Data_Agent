import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from utils.llm_pick import pick_llm
from utils.etl_tools import ETLTools
from utils.database import DatabaseUtil
from models.schema import AgentSchema, JudgeSchema, ETLAgentSchema
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langchain.tools import tool


# ETL Agent

@tool
def extract_load_tool(url:str, output_folder:str, format:str) -> str:
    """" 
            this tool extract the data from the API url and loads it into the 
            desired location destination
    
            Arg:
                url(str): The API endpoint form which to extract data
                output_folder(str): the folder where the extract data will be saved
    
            return:
                str: a message indicating the success or failure of the operation
    
            """
    etl_tools = ETLTools()
    return etl_tools.extract_load(url, output_folder, format)


@tool
def transform_load_tool(input_file_path:str, output_folder:str, output_format:str, user_question: str) -> str:
    """
    This tool transforms the data from the specified file and loads it into the
    desired location (output_folder).

    Args:
        input_file_path (str): The path to the file containing the data to be transformed.
        output_folder (str): The folder where the transformed data will be saved.
        output_format (str): The format in which to save the transformed data (csv, json, parquet).
    
    Returns:
        str: A message indicating the success or failure of the operation.

    """

    etl_tools = ETLTools()

    top_3_rows = etl_tools.transform_load_context(input_file_path)

    llm = pick_llm("high")

    prompt = f"""
                 You are a Python Data Analyst who uses Pandas to analyze data. 
            You need to provide only the Pandas Code that will help to perform the right ETL operations on the data stored in the file : {input_file_path}
            as per the user's question. Do not provide any explanation or comments, only
            the code should be provided. The code should be in a format that can be executed 
            in a Python environment with Pandas installed. 
            Don't write anything else than Pandas Code. \n
            
            Create the Pandas Dataframe from the data stored in the file : {input_file_path} and then 
            write the code to transform and save the data at {output_folder}.
            Here's the user's question: {user_question}\n
            Here's the context of the data you will be analyzing: {top_3_rows}\n

"""
    response = llm.invoke(prompt).content

     # Optional Cleaning
    pandas_code = response.strip().strip('```').strip().lstrip('python').strip()

    # Execute the Pandas code
    results = etl_tools.execute_code(pandas_code)

    return f"The data is transformed and saved at {output_folder} in {output_format} format. \n\n Pandas Code Executed: \n {pandas_code} \n\n Execution Result: \n {results}"


# toolkit
tools =[extract_load_tool, transform_load_tool]

llm = pick_llm("high")
llm_bind = llm.bind_tools(tools)

# Agent graph

def llm_node(state:ETLAgentSchema):
    messages = state.messages


    prompt = f"""
            You are a Python Data Analyst who has access to tools that can extract and load, 
            transform and load data. You will be provided with a user's question 
            and you would need to perform the right ETL operations as per the user's question. 
            If the operation is performed then inform the user and end the coversation.
            Here's the chat history: {messages}\n

    """

    response = llm_bind.invoke(prompt)
    state.messages = messages + [response]

    return state

def tool_node(state:ETLAgentSchema):
    """
    this node is respnsible for invoking the appropriate tool based on the user's question and answer
    
    """

    tools_results = []

    tools_by_name = {tool.name: tool for tool in tools}

    tool_calls = state.messages[-1].tool_calls

    for tool_call in tool_calls:

        tool = tools_by_name[tool_call['name']]
        observation = tool.invoke(tool_call['args'])

        tools_results.append(ToolMessage(content=observation, tool_call_id = tool_call['id']))

        state.messages = state.messages + tools_results

        return state   


# node and edges


etl_agent_grap = StateGraph(ETLAgentSchema)
etl_agent_grap.add_node("llm_node", llm_node)
etl_agent_grap.add_node("tool_node", tool_node)

etl_agent_grap.add_edge(START ,"llm_node")

def is_tool_call(state:ETLAgentSchema):
    tool_calls = state.messages[-1].tool_calls

    if tool_calls:
        return "tool_node"
    else:
        return "end"

    
etl_agent_grap.add_conditional_edges(
    "llm_node", is_tool_call, 
    {
        "tool_node": "tool_node",
        "end": END
    }
)
etl_agent_grap.add_edge("tool_node", "llm_node")

etl_agent = etl_agent_grap.compile()

if __name__ == "__main__":
    # Compile the Graph

    # Optional
    from IPython.display import display, Image
    img = Image(etl_agent.get_graph().draw_mermaid_png())
    with open("etl_agent_graph.png", "wb") as f:
        f.write(img.data)

    # response = etl_agent.invoke(
    #     {"messages":[HumanMessage(content="I want to extract the data from the API endpoint 'https://pokeapi.co/api/v2/pokemon' and save it to data/extract folder in the csv folder")]}
    # )


    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    input_file_path = os.path.join(project_root, "data", "extract", "extracted_data.csv")
    output_folder = os.path.join(project_root, "data", "transform")

    response = etl_agent.invoke(
         {"messages":[HumanMessage(content=f"""
            I want to transform the data stored in the '{input_file_path}' file 
            and save the transformed data in the '{output_folder}' folder in the csv format.
            The transformation should filter the data to show bulbasaur pokemon only.
        """)]}
    )    

    print(response)
