import logging
import os

import click
import uvicorn

# A2A server imports
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from dotenv import load_dotenv

# ADK imports
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

from notion_agent.agent_executer import NotionADKAgentExecutor
from notion_agent.agent import create_notion_agent

# Basic logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@click.command()
@click.option(
    "--host",
    "host",
    default=os.getenv("A2A_NOTION_HOST", "localhost"),
    show_default=True,
    help="Host for the Notion agent server."
)
@click.option(
    "--port",
    "port",
    default=int(os.getenv("A2A_NOTION_PORT", 8003)),  # Adjusted default port
    show_default=True,
    type=int,
    help="Port for the Notion agent server."
)

def main(host: str, port: int) -> None:

    if not os.getenv("NOTION_API_KEY"):
        logger.warning(
            "NOTION_API_KEY environment variable not set. "
            "The Notion agent server might fail to authenticate."
        )
    # Define AgentCard for Notion
    notion_skill = AgentSkill(
        id="notion_search",
        name="Search Notion workspace",
        description="Searches and retrieves information from Notion pages, databases, and blocks.",
        tags=["notion", "search", "retrieval", "knowledge", "workspace"],
        examples=[
            "Search for 'project plan'",
            "Find pages about Q3 goals",
            "Retrieve information from the meeting notes database",
        ],
    )


    agent_card = AgentCard(
        name="Notion Search Agent",
        description="Provides Information Retrieval services for Notion using MCP.",
        url=f"http://{host}:{port}/",  # URL is dynamically set here
        version="1.0.0",
        defaultInputModes=["text"],  # Agent primarily takes text
        defaultOutputModes=["text"],  # Agent primarily outputs audio (e.g., audio/mpeg)
        capabilities=AgentCapabilities(streaming=False, pushNotifications=False),  # TTS is typically not streaming
        skills=[notion_skill],
    )
    agent = create_notion_agent()
    runner = Runner(
        agent=agent,
        app_name=agent_card.name,
        session_service=InMemorySessionService(),
        artifact_service=InMemoryArtifactService(),
        memory_service=InMemoryMemoryService(),
    )
    agent_executor = NotionADKAgentExecutor(
        agent=agent,
        agent_card=agent_card,
        runner=runner,
    )
    request_handler = DefaultRequestHandler(
        agent_executor=agent_executor,
        task_store=InMemoryTaskStore()
    )
    a2a_app = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )
    logger.info(
        f"Starting Notion agent server at http://{host}:{port}/"
    )
    logger.info(
        f"Agent Card: {agent_card.name} - {agent_card.description}"
    )

    if agent_card.skills:
        logger.info(
            f"Agent Skills: {', '.join(skill.name for skill in agent_card.skills)}"
        )
    uvicorn.run(
        a2a_app.build(),
        host=host,
        port=port
    )

if __name__ == "__main__":
    main()       