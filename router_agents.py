from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime
import logging

from config import settings
from neon_client import neon_client
from rag_service import rag_service
from embeddings import embedding_service
from qdrant_service import qdrant_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])

class AgentCreateRequest(BaseModel):
    name: str
    description: str
    system_prompt: str

class AgentUpdateRequest(BaseModel):
    name: str
    description: str
    system_prompt: str

class AgentResponse(BaseModel):
    id: int
    name: str
    description: str
    system_prompt: str
    created_at: datetime
    updated_at: datetime

class AgentChatRequest(BaseModel):
    message: str

class AgentChatResponse(BaseModel):
    agent_id: int
    user_message_id: int
    assistant_message_id: int
    response: str

@router.post("/", response_model=AgentResponse)
async def create_agent(agent_data: AgentCreateRequest):
    """Create a new agent with the specified name, description, and system prompt"""
    try:
        query = """
            INSERT INTO agents (name, description, system_prompt, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id, name, description, system_prompt, created_at, updated_at
        """
        result = await neon_client.fetchrow(
            query,
            agent_data.name,
            agent_data.description,
            agent_data.system_prompt,
            datetime.utcnow(),
            datetime.utcnow()
        )

        if not result:
            raise HTTPException(status_code=500, detail="Failed to create agent")

        return AgentResponse(
            id=result['id'],
            name=result['name'],
            description=result['description'],
            system_prompt=result['system_prompt'],
            created_at=result['created_at'],
            updated_at=result['updated_at']
        )
    except Exception as e:
        logger.error(f"Error creating agent: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create agent: {str(e)}")

@router.get("/", response_model=List[AgentResponse])
async def list_agents():
    """Get list of all agents"""
    try:
        query = """
            SELECT id, name, description, system_prompt, created_at, updated_at
            FROM agents
            ORDER BY created_at DESC
        """
        results = await neon_client.fetch(query)

        agents = []
        for row in results:
            agents.append(AgentResponse(
                id=row['id'],
                name=row['name'],
                description=row['description'],
                system_prompt=row['system_prompt'],
                created_at=row['created_at'],
                updated_at=row['updated_at']
            ))

        return agents
    except Exception as e:
        logger.error(f"Error fetching agents: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch agents: {str(e)}")

@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: int):
    """Get a specific agent by ID"""
    try:
        query = """
            SELECT id, name, description, system_prompt, created_at, updated_at
            FROM agents
            WHERE id = $1
        """
        result = await neon_client.fetchrow(query, agent_id)

        if not result:
            raise HTTPException(status_code=404, detail="Agent not found")

        return AgentResponse(
            id=result['id'],
            name=result['name'],
            description=result['description'],
            system_prompt=result['system_prompt'],
            created_at=result['created_at'],
            updated_at=result['updated_at']
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching agent: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch agent: {str(e)}")

@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(agent_id: int, agent_data: AgentUpdateRequest):
    """Update an existing agent"""
    try:
        query = """
            UPDATE agents
            SET name = $1, description = $2, system_prompt = $3, updated_at = $4
            WHERE id = $5
            RETURNING id, name, description, system_prompt, created_at, updated_at
        """
        result = await neon_client.fetchrow(
            query,
            agent_data.name,
            agent_data.description,
            agent_data.system_prompt,
            datetime.utcnow(),
            agent_id
        )

        if not result:
            raise HTTPException(status_code=404, detail="Agent not found")

        return AgentResponse(
            id=result['id'],
            name=result['name'],
            description=result['description'],
            system_prompt=result['system_prompt'],
            created_at=result['created_at'],
            updated_at=result['updated_at']
        )
    except Exception as e:
        logger.error(f"Error updating agent: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update agent: {str(e)}")

@router.delete("/{agent_id}")
async def delete_agent(agent_id: int):
    """Delete an agent and all its messages"""
    try:
        # First delete all messages associated with this agent
        delete_messages_query = "DELETE FROM agent_messages WHERE agent_id = $1"
        await neon_client.execute(delete_messages_query, agent_id)

        # Then delete the agent
        delete_agent_query = "DELETE FROM agents WHERE id = $1"
        result = await neon_client.execute(delete_agent_query, agent_id)

        # Check if any row was affected
        if 'DELETE ' not in result or int(result.split(' ')[1]) == 0:
            raise HTTPException(status_code=404, detail="Agent not found")

        return {"message": "Agent deleted successfully"}
    except Exception as e:
        logger.error(f"Error deleting agent: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete agent: {str(e)}")

@router.post("/{agent_id}/chat", response_model=AgentChatResponse)
async def chat_with_agent(agent_id: int, chat_data: AgentChatRequest):
    """Chat with a specific agent using RAG and Gemini"""
    try:
        # Verify that the agent exists
        agent_query = "SELECT id, system_prompt FROM agents WHERE id = $1"
        agent_result = await neon_client.fetchrow(agent_query, agent_id)
        if not agent_result:
            raise HTTPException(status_code=404, detail="Agent not found")

        # Save the user's message
        insert_user_message_query = """
            INSERT INTO agent_messages (agent_id, content, role, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id
        """
        user_message_result = await neon_client.fetchrow(
            insert_user_message_query,
            agent_id,
            chat_data.message,
            "user",
            datetime.utcnow(),
            datetime.utcnow()
        )

        if not user_message_result:
            raise HTTPException(status_code=500, detail="Failed to save user message")

        user_message_id = user_message_result['id']

        # Get RAG response using the agent's system prompt and the user's message
        # For now, we'll use the standard RAG approach but with the agent's context
        rag_result = await rag_service.get_rag_response(chat_data.message)
        response_text = rag_result["answer"]

        # Save the assistant's response
        insert_assistant_message_query = """
            INSERT INTO agent_messages (agent_id, content, role, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id
        """
        assistant_message_result = await neon_client.fetchrow(
            insert_assistant_message_query,
            agent_id,
            response_text,
            "assistant",
            datetime.utcnow(),
            datetime.utcnow()
        )

        if not assistant_message_result:
            raise HTTPException(status_code=500, detail="Failed to save assistant response")

        assistant_message_id = assistant_message_result['id']

        return AgentChatResponse(
            agent_id=agent_id,
            user_message_id=user_message_id,
            assistant_message_id=assistant_message_id,
            response=response_text
        )
    except Exception as e:
        logger.error(f"Error in agent chat: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process agent chat: {str(e)}")

@router.get("/{agent_id}/messages")
async def get_agent_messages(agent_id: int, limit: int = 50, offset: int = 0):
    """Get messages for a specific agent"""
    try:
        query = """
            SELECT id, agent_id, content, role, created_at
            FROM agent_messages
            WHERE agent_id = $1
            ORDER BY created_at ASC
            LIMIT $2 OFFSET $3
        """
        results = await neon_client.fetch(query, agent_id, limit, offset)

        messages = []
        for row in results:
            messages.append({
                "id": row['id'],
                "agent_id": row['agent_id'],
                "content": row['content'],
                "role": row['role'],
                "created_at": row['created_at']
            })

        return {"messages": messages}
    except Exception as e:
        logger.error(f"Error fetching agent messages: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch agent messages: {str(e)}")