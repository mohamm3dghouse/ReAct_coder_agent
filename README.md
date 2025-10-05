# LangGraph Command Agent

This project implements a conversational AI agent using LangGraph that can interact with a Windows machine to write files and execute commands.

## Features

- **Conversational Interface:** Interact with the agent in a chat-like manner.
- **File System Operations:** Create and write files to the local file system.
- **Command Execution:** Run any command-line instruction on a Windows machine.
- **Extensible:** Built with LangGraph, making it easy to add new tools and capabilities.
- **LLM Agnostic:** While the example uses Google's Gemini-Pro model, you can easily swap it out for any other LangChain-compatible LLM that supports tool calling.
- **Error Handling:** The agent provides feedback on the success or failure of operations.

## Prerequisites

- Python 3.10+
- A Large Language Model (LLM) that supports tool calling.
- For the default configuration (Google Gemini):
    - Access to Google Cloud Platform and a configured project.
    - `gcloud` CLI authenticated with your GCP account.

## Installation

1.  **Clone the repository (or download the script).**

2.  **Install the required Python libraries:**

    ```bash
    pip install -r requirements.txt
    ```
    You may need to install additional libraries depending on the LLM you choose (e.g., `langchain-openai`, `langchain-anthropic`).

## Configuration

### 1. LLM Configuration

The agent is designed to be flexible with the choice of LLM.

#### Using Google Gemini (Default)

If you are using the default Google Gemini model, you need to configure your Google Cloud Project ID.

1.  **Open the `coder_agent.py` file.**
2.  **Locate the following line:**

    ```python
    PROJECT_ID = "your-google-cloud-project-id"
    ```

3.  **Replace `"your-google-cloud-project-id"` with your actual Google Cloud Project ID.**

4. **Make sure you are logged in google cloud CLI in your terminal**

#### Using a Different LLM

To use a different LLM (e.g., from OpenAI, Anthropic, etc.), you will need to modify the LLM setup section in `coder_agent.py`.

1.  **Import the required LLM client** from its respective LangChain library (e.g., `from langchain_openai import ChatOpenAI`).
2.  **Locate the LLM setup section:**

    ```python
    # --- LLM Setup and configuration (change it as per your LLM)---
    from langchain_google_vertexai import ChatVertexAI

    # ... (Project ID and Model Name configuration)

    # Make sure your LLM has tool calling functionaliy
    llm = ChatVertexAI(model_name=MODEL_NAME, project=PROJECT_ID, temperature=0.1)
    ```

3.  **Replace the `ChatVertexAI` instantiation** with your chosen LLM. For example, to use OpenAI's GPT-4, you would change it to:

    ```python
    # from langchain_google_vertexai import ChatVertexAI # Comment out or remove
    from langchain_openai import ChatOpenAI # Add this import

    # ...

    # Make sure your LLM has tool calling functionaliy
    # llm = ChatVertexAI(model_name=MODEL_NAME, project=PROJECT_ID, temperature=0.1) # Comment out or remove
    llm = ChatOpenAI(model="gpt-4-turbo", temperature=0) # Add your LLM
    ```
    **Important:** Ensure the LLM you choose has robust tool-calling and programming capabilities, as this is essential for the agent's functionality.

### 2. Other Configurations

-   **`RECURSION_LIMIT`**: It defines the number of LLM calls agent is allowed to make per task. You can adjust the `RECURSION_LIMIT` variable if you find that the agent is hitting its recursion limit too often for complex tasks.

## Usage

To run the agent, execute the following command in your terminal:

```bash
python coder_agent.py
```

The script will initialize the agent and you will be prompted to enter your requests.

## Example

Here is an example of how to interact with the agent:

```
--- LangGraph Command Agent Initialized (Simple History) ---
Type your requests below. Type 'quit' or 'exit' to end the session.

You: create a file named "hello.txt" with the content "Hello, World!"

--- Agent Processing ---
...
--- Agent Turn Finished ---
Agent: Successfully wrote content to file 'hello.txt'.

You: run the command "dir"

--- Agent Processing ---
...
--- Agent Turn Finished ---
Agent: Return Code: 0
STDOUT:
---
 Volume in drive C is OS
 Volume Serial Number is XXXX-XXXX

 Directory of C:\Users\User_Name\Desktop

...
2024-07-23  03:04 PM    <DIR>          .
2024-07-23  03:04 PM    <DIR>          ..
2024-07-23  02:59 PM             6,216 coder_agent.py
2024-07-23  03:04 PM               884 hello.txt
               2 File(s)          7,100 bytes
               2 Dir(s)  ... bytes free
---
STDERR:
---

---

You: quit
Exiting agent session.
```

## ⚠️ A Note on Security

This script gives a Large Language Model the ability to execute arbitrary commands on your machine. This is a powerful capability that can have unintended consequences.

- **Review all commands:** Always carefully review the commands the agent proposes to execute before confirming.
- **Run in a controlled environment:** It is highly recommended to run this script in a sandboxed or virtualized environment, especially when testing or using it for the first time.
- **Do not expose to untrusted users:** Do not run this agent on a machine that is accessible to untrusted users or on a public network without proper security measures.

Use this tool with caution and at your own risk.
