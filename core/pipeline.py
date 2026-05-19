from core.session import new_session
from agents import (
    input_agent,
    transcription_agent,
    perception_agent,
    memory_agent,
    context_agent,
    reasoning_agent,
    decision_agent,
    output_agent,
    evaluation_agent,
)

import uuid


def run_pipeline(file_bytes: bytes, filename: str) -> dict:
    session = new_session(str(uuid.uuid4()))

    session = input_agent.run(session, file_bytes, filename)
    session = transcription_agent.run(session)
    session = perception_agent.run(session)
    session = memory_agent.run(session)
    session = context_agent.run(session)
    session = reasoning_agent.run(session)
    session = decision_agent.run(session)
    session = output_agent.run(session)
    session = evaluation_agent.run(session)

    return session
