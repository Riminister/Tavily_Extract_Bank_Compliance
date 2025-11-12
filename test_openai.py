"""
Test program for OpenAI API integration.
This script demonstrates how to use the OpenAI API to perform basic operations.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file
env_path = Path('.') / '.env'
load_dotenv(dotenv_path=env_path)


def test_openai_api():
    """
    Test function to perform a basic operation using OpenAI API.
    """
    # Get API key from environment variable
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        print("ERROR: OPENAI_API_KEY not found in environment variables.")
        print("Please set your OpenAI API key in a .env file or as an environment variable.")
        print("You can get an API key from: https://platform.openai.com/api-keys")
        return
    
    try:
        # Initialize OpenAI client
        print("Initializing OpenAI client...")
        client = OpenAI(api_key=api_key)
        
        # Perform a test chat completion
        print("\nPerforming test chat completion: 'Say hello in one sentence'...")
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "user", "content": "Say hello in one sentence"}
            ],
            max_tokens=50
        )
        
        # Display results
        print("\n" + "="*80)
        print("OPENAI API TEST RESULTS")
        print("="*80)
        print(f"Model: {response.model}")
        print(f"Usage - Prompt tokens: {response.usage.prompt_tokens}")
        print(f"Usage - Completion tokens: {response.usage.completion_tokens}")
        print(f"Usage - Total tokens: {response.usage.total_tokens}")
        print(f"\nResponse:")
        print(f"{response.choices[0].message.content}")
        
        print("\n" + "="*80)
        print("Test completed successfully!")
        print("="*80)
        
    except Exception as e:
        print(f"\nERROR: Failed to perform OpenAI API call: {str(e)}")
        print("\nPossible issues:")
        print("1. Invalid API key")
        print("2. Network connectivity issues")
        print("3. API service unavailable")
        print("4. Insufficient API credits/quota")
        raise


if __name__ == "__main__":
    test_openai_api()

