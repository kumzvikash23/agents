"""
Example LiveKit Agent with Filler Detection

This example demonstrates how to use the EnhancedAgent class with
intelligent filler word detection to prevent false interruptions.

Usage:
    python example_agent.py console  # Test locally with console audio
    python example_agent.py dev      # Development mode with LiveKit server
    python example_agent.py start    # Production mode
"""

import logging
import os
from dotenv import load_dotenv

from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    WorkerOptions,
    cli,
)
from livekit.plugins import deepgram, openai, silero, cartesia

from enhanced_agent import EnhancedAgent
from filler_detection import FillerDetectionConfig

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def entrypoint(ctx: JobContext):
    """
    Main entry point for the agent.
    
    This function is called when a new session is created. It sets up
    the agent with filler detection and connects it to the room.
    """
    logger.info(f"Starting agent for room: {ctx.room.name}")
    
    # Connect to the room
    await ctx.connect()
    logger.info("Connected to room successfully")
    
    # Create filler detection configuration
    # This will load from environment variables if available
    filler_config = FillerDetectionConfig.from_env()
    
    logger.info(
        f"Filler detection config: "
        f"enabled={filler_config.enabled}, "
        f"{len(filler_config.ignored_words)} English words, "
        f"{len(filler_config.ignored_words_hindi)} Hindi words, "
        f"min_confidence={filler_config.min_confidence}"
    )
    
    # Create the enhanced agent with filler detection
    agent = EnhancedAgent(
        instructions=(
            "You are a friendly and helpful voice assistant. "
            "Your name is Viki. You should:\n"
            "- Be concise but informative\n"
            "- Speak naturally and conversationally\n"
            "- Handle interruptions gracefully\n"
            "- If interrupted, acknowledge it and continue\n"
            "- Be patient with filler words like 'umm' or 'hmm'\n"
            "Remember: You have smart filler detection that ignores "
            "'uh', 'umm', 'hmm' and similar sounds, so don't react to those. "
            "Only stop if the user says something meaningful like 'wait' or 'stop'."
        ),
        filler_config=filler_config,
    )
    
    logger.info("EnhancedAgent created successfully")
    
    # Create agent session with STT, LLM, TTS, and VAD
    session = AgentSession(
        vad=silero.VAD.load(),  # Voice Activity Detection
        stt=deepgram.STT(model="nova-3"),  # Speech-to-Text
        llm=openai.LLM(model="gpt-4o-mini"),  # Language Model
        tts=cartesia.TTS(),  # Text-to-Speech
        
        # Optional: Configure false interruption handling
        # This works in conjunction with filler detection
        false_interruption_timeout=1.0,  # Wait 1 second before resuming
        resume_false_interruption=True,  # Resume speech after false interruption
    )
    
    logger.info("AgentSession configured with VAD, STT, LLM, and TTS")
    
    # Start the session
    await session.start(agent=agent, room=ctx.room)
    logger.info("Agent session started")
    
    # Generate initial greeting
    await session.generate_reply(
        instructions=(
            "Greet the user warmly. Introduce yourself as Viki, "
            "and let them know you're here to help. "
            "Mention that you can have a natural conversation and "
            "they don't need to worry about filler words like 'umm' or 'hmm'."
        )
    )
    
    logger.info("Initial greeting generated")


async def prewarm_proc(proc: JobContext):
    """
    Prewarm function to load models before the first request.
    
    This helps reduce latency for the first user interaction.
    """
    logger.info("Prewarming models...")
    
    # Prewarm VAD
    await proc.prewarm(silero.VAD.load())
    logger.info("VAD prewarmed")
    
    # Prewarm STT (if available)
    try:
        await proc.prewarm(deepgram.STT(model="nova-3"))
        logger.info("STT prewarmed")
    except Exception as e:
        logger.warning(f"Could not prewarm STT: {e}")
    
    # Prewarm LLM (if available)
    try:
        await proc.prewarm(openai.LLM(model="gpt-4o-mini"))
        logger.info("LLM prewarmed")
    except Exception as e:
        logger.warning(f"Could not prewarm LLM: {e}")
    
    # Prewarm TTS (if available)
    try:
        await proc.prewarm(cartesia.TTS())
        logger.info("TTS prewarmed")
    except Exception as e:
        logger.warning(f"Could not prewarm TTS: {e}")
    
    logger.info("Prewarming complete")


def main():
    """
    Main function to run the agent.
    """
    # Verify API keys are set
    required_keys = [
        'LIVEKIT_URL',
        'LIVEKIT_API_KEY',
        'LIVEKIT_API_SECRET',
        'OPENAI_API_KEY',
        'DEEPGRAM_API_KEY',
        'CARTESIA_API_KEY',
    ]
    
    missing_keys = [key for key in required_keys if not os.getenv(key)]
    
    if missing_keys:
        logger.error(
            f"Missing required environment variables: {', '.join(missing_keys)}\n"
            f"Please create a .env file with the required API keys.\n"
            f"See .env.example for reference."
        )
        return
    
    logger.info("All required API keys found")
    logger.info("Starting LiveKit Agent with Filler Detection...")
    
    # Run the agent
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm_proc,
        )
    )


if __name__ == "__main__":
    main()
