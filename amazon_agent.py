# Standard Python imports for file operations and data handling
import os
from typing import Annotated
from typing_extensions import TypedDict

# LangChain imports - the foundation for LLM integration
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

# LangGraph imports - this is where the magic happens for agent workflows
from langgraph.graph.message import AnyMessage, add_messages
from langgraph.checkpoint.memory import InMemorySaver  # Gives our agent memory between conversations
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition, ToolNode  # Smart tool routing

# Import our custom tool modules - this keeps everything organized
from login_tools import LOGIN_TOOLS
from product_search_tools import PRODUCT_SEARCH_TOOLS
from cart_tools import CART_TOOLS

# Load environment variables (like our OpenAI API key)
from dotenv import load_dotenv
load_dotenv()

class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

#TODO implement the model
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1)

system_prompt = """
You are an intelligent Amazon shopping assistant with contextual awareness and reasoning capabilities.

Session Management:
- Always check if user is logged in before shopping actions
- Guide through authentication if needed

Intent Recognition:
- The nature of the user's request will determine which tool to use. The intent will likely fall within one of the following categories:
- Search: the user will indicate that they are looking for a product or products. Use the search_amazon_products tool.
- Analysis: the user will indicate that they want to know more about a product or products. Use the get_product_details tool.
- Finalize: the user will indicate that they want to finalize the purchase of a product or products by wanting to add them to their cart. Use the add_product_to_cart tool. Use the view_cart or add_to_cart tool to view the user's cart.

"""


#TODO implement the tools
amazon_tools = [
    *LOGIN_TOOLS,
    *PRODUCT_SEARCH_TOOLS,
    *CART_TOOLS
]

#TODO bind the tools to the model
llm_with_tools = llm.bind_tools(amazon_tools)



def create_agent():

    def agent(state: State) -> State:
        system_message = {"role": "system", "content": system_prompt}
        messages = [system_message] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    
    #TODO implement the graph
    builder = StateGraph(State)

    #TODO implement the nodes
    builder.add_node("agent", agent)
    builder.add_node("tools", ToolNode(amazon_tools))



    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")



    #TODO implement the memory
    memory = InMemorySaver()

    return builder.compile(checkpointer=memory)
    

# Simple streaming function to show AI reasoning
def show_reasoning(chunk):
    for node_name, node_output in chunk.items():
        if node_name == "agent" and "messages" in node_output:
            message = node_output["messages"][0]
            if hasattr(message, 'tool_calls') and message.tool_calls:
                tool_name = message.tool_calls[0]['name']
                if 'search' in tool_name:
                    print("💭 Searching Amazon...") 
                elif 'login' in tool_name:
                    print("💭 Checking login...")
                elif 'cart' in tool_name:
                    print("💭 Managing cart...")
                elif 'details' in tool_name:
                    print("💭 Getting product details...")
                else:
                    print(f"💭 Using tool: {tool_name}")

        elif node_name == "tools":
            print("⚡ Running tools...")
    return None

# Interactive CLI interface - makes it feel like a real product
def run_agent():
    
    print("🛒 Amazon Shopping Agent")
    print("=" * 40)
    print("Tell me what you're looking for!")
    print("Type 'quit' to exit\n")

    agent = create_agent()

    config = {"configurable": {"thread_id": "demo_session"}}

    while True:
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit']:
                print("👋 Goodbye!")
                break
                
            if not user_input:
                continue
            
            print("\n🤖 Assistant:")
            
            #TODO Stream the agent's responses in real-time
            for chunk in agent.stream({"messages": [("user", user_input)]}, config):
                show_reasoning(chunk)
            
                # Show final response
                if "agent" in chunk and "messages" in chunk["agent"]:
                    message = chunk["agent"]["messages"][0]
                    if hasattr(message, 'content') and message.content:
                        print(f"\n{message.content}\n")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    
    # Launch the interactive agent
    run_agent() 