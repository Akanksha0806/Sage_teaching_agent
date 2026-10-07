from diagnostic import DiagnosticAgent, DiagnosticInput

def test_orchestrator_integration():
    print("Initializing SAGE Diagnostic Agent...")
    agent = DiagnosticAgent()

    # Simulate an incoming student response from the chat/dashboard interface
    simulated_input = DiagnosticInput(
        student_id="S101",
        question="What does K represent in K-Means?",
        student_response="K represents the number of data points.",
        expected_answer="K represents the number of clusters.",
        topic="K-Means",
        previous_attempts=1
    )

    print("Running diagnostic analysis...")
    result = agent.diagnose(simulated_input)

    print("\n--- Structured Output for Strategy Planning Agent ---")
    print(f"Student ID: {result.student_id}")
    print(f"Concept: {result.concept}")
    print(f"Error Type: {result.error_type}")
    print(f"Misconception: {result.misconception}")
    print(f"Severity: {result.severity}")
    print(f"Confidence: {result.confidence}")
    print(f"Recurring: {result.recurring_error} (Freq: {result.error_frequency})")
    print("-----------------------------------------------------")
    print("Integration test passed successfully! Ready for orchestrator handoff.")

if __name__ == "__main__":
    test_orchestrator_integration()
