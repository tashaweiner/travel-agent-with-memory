"""Entry point for the Travel Agent CLI."""

import sys

from src.config import config
from src.agents import TravelAgent, AgentFactory
from src.memory import summarize_and_store


def print_welcome():
    """Print the welcome message."""
    print("\n" + "=" * 60)
    print("         ✈️  Travel Agent AI - Flight Booking Assistant")
    print("=" * 60)
    print("\nHello! I'm your travel agent assistant.")
    print("I can help you find and book domestic US flights.")
    print("\nType 'quit' or 'exit' to end the conversation.")
    print("-" * 60 + "\n")


def validate_configuration() -> bool:
    """Validate that all required configuration is in place.
    
    Returns:
        bool: True if configuration is valid, False otherwise
    """
    print("Checking configuration...")
    
    # Validate Bedrock
    if not config.validate_bedrock():
        print("\n⚠️  AWS Bedrock configuration issue.")
        print("Make sure you're logged in with: aws sso login --profile dev")
        return False
    print("✓ AWS Bedrock configured")
    
    # Validate Amadeus
    if not config.validate_amadeus():
        print("\n⚠️  Amadeus API credentials not configured.")
        print("Please set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET in .env")
        return False
    print("✓ Amadeus API configured")
    
    print()
    return True


def main():
    """Run the Travel Agent CLI."""
    # Validate configuration before starting
    if not validate_configuration():
        print("\nPlease fix the configuration issues above and try again.")
        sys.exit(1)
    
    # Create the agent (factory caches it for the session)
    try:
        AgentFactory.create_agent("travel")
    except Exception as e:
        print(f"\nError creating agent: {e}")
        print("Please check your configuration and try again.")
        sys.exit(1)
    
    # Print welcome message
    print_welcome()
    
    # Main conversation loop; buffer turns for session summarization on exit
    session_id = "cli-session"
    conversation_turns: list[dict] = []

    def _summarize_on_exit() -> None:
        """Summarize conversation and store as last_session_summary; ignore errors."""
        try:
            summarize_and_store(session_id, conversation_turns)
        except Exception:
            pass  # Exit cleanly even if summarization fails

    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()
            
            # Check for exit commands
            if not user_input:
                continue
            if user_input.lower() in ["quit", "exit", "bye", "q"]:
                _summarize_on_exit()
                print("\nTravel Agent: Thank you for using Travel Agent AI!")
                print("Have a wonderful trip! ✈️\n")
                break
            
            # Get agent response
            print("\nTravel Agent: ", end="", flush=True)
            response = TravelAgent.get_response(user_input, session_id=session_id)
            print(response)
            print()
            # Buffer turns for session summarization on exit
            conversation_turns.append({"role": "user", "content": user_input})
            conversation_turns.append({"role": "assistant", "content": response})
            
        except KeyboardInterrupt:
            _summarize_on_exit()
            print("\n\nTravel Agent: Goodbye! Safe travels! ✈️\n")
            break
        except Exception as e:
            print(f"\nAn error occurred: {e}")
            print("Please try again.\n")


if __name__ == "__main__":
    main()
