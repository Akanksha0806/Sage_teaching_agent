from orchestrator.orchestrator import Orchestrator


def start_chat():
    """
    Start the SAGE student chat interface.
    """

    orchestrator = Orchestrator()

    print("=" * 50)
    print("          SAGE LEARNING SYSTEM")
    print("=" * 50)

    student_id = input("Enter Student ID: ")

    print("\nType 'exit' to end the session.\n")

    while True:

        message = input("You: ").strip()

        if not message:
            print("SAGE: Please enter a request.")
            continue

        if message.lower() == "exit":
            print("SAGE: Goodbye!")
            break

        result = orchestrator.process_request(
            student_id,
            message
        )

        if not result["success"]:
            print("\nSAGE:", result["message"])
            continue

        print("\nSAGE:")
        print("Hello", result["student_name"])

        print("Request:", result["message"])

        print("Routed to:", result["route"])

        print("\nStudent Context:")
        print("Learning goals:",
              result["context"]["learning_goals"])

        print("Target concepts:",
              result["context"]["target_concepts"])

        print("Known concepts:",
              result["context"]["known_concepts"])

        print("Weak concepts:",
              result["context"]["weak_concepts"])

        print("Learning preferences:",
              result["context"]["learning_preferences"])

        print("\nAgent Response:")

        agent_result = result["agent_result"]

        if agent_result["success"]:
            print(agent_result["response"])
        else:
            print(agent_result["message"])

        print()


if __name__ == "__main__":
    start_chat()
