from .feature import feature_logic
from ..dummy_pr1.main_orchestrator import orchestrate

def main():
    orchestrate()
    for i in range(3, 8):
        print(f"Input: {i}, Output: {feature_logic(i)}")

if __name__ == "__main__":
    main()
