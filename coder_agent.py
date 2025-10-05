import subprocess
import os
import traceback
from typing import Annotated, TypedDict

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

# --- LLM Setup and configuration (change it as per your LLM)---
from langchain_google_vertexai import ChatVertexAI


# --- Configuration ---
# Replace with your Project ID
PROJECT_ID = "your-google-cloud-project-id"
MODEL_NAME = "gemini-2.5-flash" # Use a model good at tool use and capable
MODEL_NAME = 'gemini-2.5-pro'
RECURSION_LIMIT = 35 # Recursion limit for each task assigned to LLM

if PROJECT_ID == "your-google-cloud-project-id": # Basic check if using placeholder
    print("Warning: Please replace 'your-google-cloud-project-id' with your actual Google Cloud Project ID.")

# Make sure your LLM has tool calling functionaliy
llm = ChatVertexAI(model_name=MODEL_NAME, project=PROJECT_ID, temperature=0.1)


# --- Tool Definitions ---
# (Tool definitions for write_file and run_command remain exactly the same as before)
@tool
def write_file(file_path: str, text: str) -> str:
    """
    Writes the given text content to a file at the specified path.
    If the file exists, it will be overwritten. Use for creating/replacing files.

    Args:
        file_path: The relative or absolute path for the file.
        text: The full text content to write. Include newlines (\n).

    Returns:
        Confirmation message on success or an error message on failure.
    """
    print(f"\n--- Executing Tool: write_file ---")
    print(f"File Path: {file_path}")
    print(f"Content (start):\n{text[:250]}{'...' if len(text) > 250 else ''}\n")
    try:
        directory = os.path.dirname(file_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
            print(f"Ensured directory exists: {directory}")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(text)
        success_msg = f"Successfully wrote content to file '{file_path}'."
        print(success_msg)
        print(f"---------------------------------\n")
        return success_msg
    except Exception as e:
        error_msg = f"Error writing to file '{file_path}': {type(e).__name__} - {str(e)}\n{traceback.format_exc()}"
        print("--- Tool Error ---")
        print(error_msg)
        print("------------------\n")
        return error_msg

@tool
def run_command(command: str) -> str:
    """
    Runs a command in Windows CMD and returns output/error. Use for execution, file listing etc.

    Args:
        command: The command string to execute.

    Returns:
        String with Return Code, STDOUT, and STDERR.
    """
    print(f"\n--- Executing Tool: run_command ---")
    print(f"Command: {command}")
    try:
        process = subprocess.run(
            f'cmd /c "{command}"', shell=True, capture_output=True, text=True,
            encoding='utf-8', errors='ignore', check=False
        )
        output = f"Return Code: {process.returncode}\n"
        output += f"STDOUT:\n---\n{(process.stdout or '').strip()}\n---\n"
        output += f"STDERR:\n---\n{(process.stderr or '').strip()}\n---\n"
        print(f"--- Tool Output ---")
        print(output.strip())
        print(f"-------------------\n")
        return output.strip()
    except Exception as e:
        error_message = f"Failed to execute command '{command}'. Error: {type(e).__name__} - {str(e)}\n{traceback.format_exc()}"
        print(f"\n--- Tool Error ---")
        print(error_message)
        print(f"------------------\n")
        return error_message


# --- Agent State ---
class AgentState(TypedDict):
    # The state still holds messages, but it's managed externally per turn now
    messages: Annotated[list[BaseMessage], add_messages]

# --- Tool Setup ---
tools = [write_file, run_command]
tool_node = ToolNode(tools)
model_with_tools = llm.bind_tools(tools, tool_choice=None)

# Define the system prompt (same as before)
system_prompt_template = """You are a helpful AI assistant expert at writing files and executing commands on a Windows machine.
You have access to two tools: `write_file` (for writing content to files) and `run_command` (for executing CMD commands like `python script.py` or `dir`).
Plan step-by-step based on the user's request in the ongoing conversation.
Use `write_file` FIRST if file creation/modification is needed.
Use `run_command` for execution AFTER files are ready, or for other commands.
Analyze tool outputs (success messages, return codes, STDOUT, STDERR) to determine the next step or formulate your final response.
Execute the plan sequentially using the correct tool for each step within a single user turn.
Provide a clear summary of actions and results back to the user."""

# --- Agent Logic Nodes ---
# They operate on the 'messages' passed in the state for the *current* execution.

def should_continue(state: AgentState):
    """Determines whether to continue the agent loop (call tools) or end the current turn."""
    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage):
        if last_message.tool_calls:
            print("\n--- Decision: Routing to Tools ---")
            return "tools"
        else:
             print("\n--- Decision: LLM Responded - Routing to End ---")
             return END
    print(f"\n--- Decision: Unexpected end state ({type(last_message).__name__}) - Routing to End ---")
    return END

def call_model(state: AgentState):
    """Calls the LLM with the messages provided in the current state."""
    print("\n--- Calling LLM ---")
    messages = state["messages"] # Gets the history passed in for this specific run
    # System prompt is expected to be part of the incoming 'messages' list
    # print(f"Messages count sent to LLM: {len(messages)}") # Debugging history length
    try:
        response = model_with_tools.invoke(messages) # Invoke with the current history
        print("--- LLM Response ---")
        if isinstance(response, AIMessage):
            print(f"Content: {response.content}")
            if response.tool_calls:
                print("Tool Calls:")
                for tc in response.tool_calls:
                    print(f"  - Tool: {tc['name']}, Args: {tc['args']}")
            else:
                print("Tool Calls: None")
        else:
            print(f"Unexpected Response Type: {type(response).__name__}")
        print("--------------------\n")
        # Return the delta to be added by add_messages internally for *this run*
        return {"messages": [response]}
    except Exception as e:
        error_msg = f"Error during LLM invocation: {type(e).__name__} - {str(e)}"
        print(f"\n--- LLM Invocation Error ---")
        print(error_msg)
        print(traceback.format_exc())
        print("----------------------------\n")
        return {"messages": [AIMessage(content=f"Sorry, I encountered an error processing your request: {error_msg}")]}


# --- Graph Definition ---
workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)
workflow.add_edge(START, "agent")
workflow.add_conditional_edges(
    "agent", should_continue, {"tools": "tools", END: END}
)
workflow.add_edge("tools", "agent")


# --- Compiling the Graph ---
app = workflow.compile()

# --- Interactive Chat Loop with Manual History ---
print("--- LangGraph Command Agent Initialized (Simple History) ---")
print("Type your requests below. Type 'quit' or 'exit' to end the session.")

# Initialize conversation history MANUALLY
conversation_history: list[BaseMessage] = [
    SystemMessage(content=system_prompt_template)
]

while True:
    try:
        user_input = input("\nYou: ")
        if user_input.lower() in ["quit", "exit"]:
            print("Exiting agent session.")
            break

        if not user_input.strip():
            continue

        # 1. Append user message to the manual history
        conversation_history.append(HumanMessage(content=user_input))

        # 2. Prepare graph input using the *current full* history
        graph_input = {"messages": conversation_history}

        print("\n--- Agent Processing ---")
        final_state_of_run = None

        # 3. Stream the graph execution for this turn
        for step_output in app.stream(graph_input, {"recursion_limit": RECURSION_LIMIT}, stream_mode="values"):
            # Optional: Print intermediate steps if needed
            # last_msg = step_output["messages"][-1]
            # if isinstance(last_msg, AIMessage) and last_msg.tool_calls: print("...")
            # elif isinstance(last_msg, ToolMessage): print("...")

            final_state_of_run = step_output # Track the last state yielded

        print("\n--- Agent Turn Finished ---")

        # 4. Update the manual history list with the final state from the run
        if final_state_of_run and final_state_of_run.get("messages"):
            # The final state contains the input history PLUS messages added during the run
            conversation_history = final_state_of_run["messages"]

            # 5. Print the agent's response (the last message in the updated history)
            agent_response_message = conversation_history[-1]
            if isinstance(agent_response_message, AIMessage):
                 print(f"Agent: {agent_response_message.content}")
            else:
                 # Handle cases where the graph might end unexpectedly after a tool call etc.
                 print(f"Agent: (Graph ended with non-AIMessage: {type(agent_response_message).__name__})")
                 # Find the last AIMessage if available for context
                 last_ai_msg = next((msg for msg in reversed(conversation_history) if isinstance(msg, AIMessage)), None)
                 if last_ai_msg:
                     print(f"Agent's previous thought/response:\n{last_ai_msg.content}")

        else:
            # Graph execution might have failed entirely or returned an empty state
            print("Agent: (No response generated or error occurred during graph execution)")
            # Consider removing the last human message if the turn failed completely
            # if conversation_history and isinstance(conversation_history[-1], HumanMessage):
            #     conversation_history.pop()

    except Exception as e:
        print(f"\n--- An error occurred in the chat loop ---")
        print(f"{type(e).__name__}: {e}")
        print(traceback.format_exc())
        print("------------------------------------------")
        print("Attempting to continue...")