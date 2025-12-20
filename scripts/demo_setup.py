"""Demo setup script - creates example prompts and datasets."""
import asyncio
import json
from pathlib import Path
from sqlalchemy.orm import Session
from src.database.connection import SessionLocal, init_db
from src.core.prompt_manager import PromptManager
from src.core.evaluation_manager import EvaluationManager


async def setup_demo():
    """Set up demo data."""
    db: Session = SessionLocal()
    try:
        # Initialize database
        init_db()
        
        prompt_manager = PromptManager(db)
        eval_manager = EvaluationManager(db)
        
        # Create example prompt
        print("Creating example prompt...")
        prompt = prompt_manager.create_prompt(
            name="math_assistant",
            description="A helpful math assistant that answers questions",
            template="""You are a helpful math assistant. Answer the following question clearly and concisely.

Question: {question}

Provide your answer in JSON format:
{
  "answer": "your answer here",
  "explanation": "brief explanation"
}""",
            input_schema={
                "type": "object",
                "properties": {
                    "question": {"type": "string"}
                },
                "required": ["question"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "answer": {"type": "string"},
                    "explanation": {"type": "string"}
                },
                "required": ["answer"]
            },
        )
        print(f"Created prompt: {prompt.name} (ID: {prompt.id})")
        
        # Load and create example dataset
        print("Loading example dataset...")
        dataset_path = Path("datasets/examples/math_qa.json")
        if dataset_path.exists():
            with open(dataset_path) as f:
                dataset_data = json.load(f)
            
            dataset = eval_manager.create_dataset(
                name=dataset_data["name"],
                description=dataset_data["description"],
                test_cases=dataset_data["test_cases"],
            )
            print(f"Created dataset: {dataset.name} (ID: {dataset.id})")
        else:
            print("Dataset file not found, skipping...")
        
        print("\nDemo setup complete!")
        print(f"Prompt ID: {prompt.id}")
        print(f"Dataset ID: {dataset.id if 'dataset' in locals() else 'N/A'}")
        print("\nYou can now:")
        print(f"1. Run evaluation: POST /api/v1/evaluations")
        print(f"2. Run improvement cycle: POST /api/v1/improvements/cycles")
        print(f"3. View prompts: GET /api/v1/prompts/{prompt.id}")
        
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(setup_demo())

