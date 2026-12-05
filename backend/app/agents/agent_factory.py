from app.agents.scam_agent import ScamAgent, ScamDetectionAgent


def create_agent(settings) -> ScamAgent | None:
    """Construction does not import the optional SDK, inspect credentials, or contact AWS."""
    return ScamDetectionAgent(settings) if settings.enable_bedrock else None
