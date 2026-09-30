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
        message = input("You: ")

        if message.lower() == "exit":
            print("SAGE: Goodbye!")
            break

        result = orchestrator.process_request(
            student_id,
            message
        )

        if not result["success"]:
            print("SAGE:", result["message"])
            continue

        print("\nSAGE:")
        print("Hello", result["student_name"])
        print("Your request:", result["message"])

        print("\nStudent Context:")
        print(result["context"])
        print()


if __name__ == "__main__":
    start_chat()
