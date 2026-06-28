from langchain_google_genai import ChatGoogleGenerativeAI
import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from tavily import TavilyClient
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, MessagesState, START, END

load_dotenv()
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


topic = input("Enter the query: ")

class State(TypedDict):
    topic: str

    research_data: str

    article: str

    email: str

    report: str

    feedback: str

    approved: bool



@tool
def Research_information(query: str):
    """You are an AI Research Assistant.

Rules

1. ALWAYS call Tavily Tool.
2. Never answer from memory.
3. Summarize findings.
4. Mention important facts.
5. Return clean research notes. """
    return tavily_client.search(query=query)

def Article_writer(state: State):
    feedback = state.get("feedback", "")

    prompt = f"""
    Research

    {state["research_data"]}

    Previous Feedback

    {feedback}

    Write a professional article.
    If feedback exists, improve the article according to it.
"""
    article = model.invoke(prompt)

    return {
        "article": article.content
    }


 
def Email_Agent(state: State):
    """You are an Email Marketing Specialist."""
    prompt = f"""
      You are an Email Marketing Specialist.

    Your responsibilities:
    - Convert the given article into a professional marketing email.
    - Write an attractive subject line.
    - Keep the email concise and engaging.
    - Include a clear Call-To-Action (CTA).
    - Use a professional and friendly tone.

    Article:
     {state["article"]}
    """

    response = model.invoke(prompt)

    return {
        "email": response.content
    }


def Report_Agent(state: State):
    """You are a Report Writing Specialist."""
    prompt = f"""
      You are a Report Writing Specialist.

    Your responsibilities:
    - Convert the given article into a professional report.
    - Write an attractive title.
    - Keep the report concise and engaging.
    - Include a clear summary.
    - Use a professional and friendly tone.

    Article:
     {state["article"]}
    """

    response = model.invoke(prompt)

    return {
        "report": response.content
    }




def research_info(state:State):
    """ research information using Tavily Search.You MUST always use the  search tool before answering. """
   
    result = agent.invoke({
        "messages":[
            {
                "role":"system",
                "content":f"You are a research assistant. You MUST always use the search tool before answering."
            },
            {
                "role":"user",
                "content":f"Research information about {state['topic']}"
            }
        ]
    })

    return {
    "research_data": result["messages"][-1].content
    }


def human_approval(state):


    print(state["article"])

    decision = input("Approve? (y/n): ").lower().strip()

   
    if decision in ["y",  "yes"]:

        return {

            "approved":True

        }

    feedback=input("Feedback:")

    return{

        "approved":False,

        "feedback":feedback

     }


def approval_router(state: State):

    if state.get("approved", False):
        return "approved"

    return "rejected"


model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    api_key=os.getenv("GEMINI_API_KEY"))



agent = create_agent(model,tools=[Research_information])


graph = StateGraph(State)

graph.add_node("research_info", research_info)
graph.add_node("article_writer", Article_writer)
graph.add_node("human_approval", human_approval)
graph.add_node("email_agent", Email_Agent)
graph.add_node("report_agent", Report_Agent)

graph.add_edge(START, "research_info")
graph.add_edge("research_info", "article_writer")
graph.add_edge("article_writer", "human_approval")

graph.add_conditional_edges(
    "human_approval",
    approval_router,
    {
        "approved": "email_agent",
        "rejected": "article_writer",
    },
)

graph.add_edge("email_agent", "report_agent")
graph.add_edge("report_agent", END)


app = graph.compile()


result = app.invoke(
    {
        "topic": topic,
        "feedback": "",
        "approved": False
    }
)

print(result)