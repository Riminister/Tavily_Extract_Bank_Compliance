"""
Test program for Tavily API integration.
This script demonstrates how to use the Tavily API to perform web searches.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from tavily import TavilyClient

# Load environment variables from .env file
env_path = Path('.') / '.env'
load_dotenv(dotenv_path=env_path)


def test_tavily_search():
    """
    Test function to perform a search using Tavily API.
    """
    # Get API key from environment variable
    api_key = os.getenv("TAVILY_API_KEY")
    
    if not api_key:
        print("ERROR: TAVILY_API_KEY not found in environment variables.")
        print("Please set your Tavily API key in a .env file or as an environment variable.")
        print("You can get an API key from: https://tavily.com/")
        return
    
    try:
        # Initialize Tavily client
        print("Initializing Tavily client...")
        client = TavilyClient(api_key=api_key)
        
        # Perform a test search
        print("\nPerforming test search: 'Python programming best practices'...")
        response = client.search(
            query="Python programming best practices",
            search_depth="basic",  # Options: "basic" or "advanced"
            max_results=5
        )
        
        # Display results
        print("\n" + "="*80)
        print("SEARCH RESULTS")
        print("="*80)
        print(f"Query: {response.get('query', 'N/A')}")
        print(f"Number of results: {len(response.get('results', []))}")
        print("\nResults:")
        
        for i, result in enumerate(response.get('results', []), 1):
            print(f"\n--- Result {i} ---")
            print(f"Title: {result.get('title', 'N/A')}")
            print(f"URL: {result.get('url', 'N/A')}")
            print(f"Content: {result.get('content', 'N/A')[:200]}...")  # First 200 chars
            print(f"Score: {result.get('score', 'N/A')}")
        
        print("\n" + "="*80)
        print("Test completed successfully!")
        print("="*80)
        
    except Exception as e:
        print(f"\nERROR: Failed to perform search: {str(e)}")
        print("\nPossible issues:")
        print("1. Invalid API key")
        print("2. Network connectivity issues")
        print("3. API service unavailable")
        raise


if __name__ == "__main__":
    test_tavily_search()

