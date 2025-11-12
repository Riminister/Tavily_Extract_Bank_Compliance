"""
Main program for Compliance Researcher API.
This program orchestrates the complete workflow:
1. Receives search parameters (date, topics)
2. Calls Tavily API to perform advanced AI search
3. Filters and scores results using OpenAI API
4. Returns filtered, scored JSON results
"""

import os
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv
from tavily import TavilyClient
from openai import OpenAI

# Load environment variables from .env file
env_path = Path('.') / '.env'
load_dotenv(dotenv_path=env_path)


def load_compliance_topics_from_json(json_path: str = "compliance_topics.json") -> List[str]:
    """
    Load compliance topics from JSON configuration file.
    
    Args:
        json_path: Path to the JSON file containing compliance topics
    
    Returns:
        List of compliance topics, or default list if file not found
    """
    default_topics = ["private banking", "banking compliance", "regulatory updates"]
    
    try:
        topics_file = Path(json_path)
        if topics_file.exists():
            with open(topics_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                topics = config.get("compliance_topics", default_topics)
                print(f"✓ Loaded {len(topics)} compliance topics from {json_path}")
                return topics
        else:
            print(f"⚠ Topics file {json_path} not found, using default topics")
            return default_topics
    except Exception as e:
        print(f"⚠ Error loading topics from {json_path}: {str(e)}, using default topics")
        return default_topics


def search_tavily(query: str, search_depth: str = "advanced", max_results: int = 20) -> Dict:
    """
    Step 2: Calls Tavily API to perform advanced AI search.
    
    Args:
        query: Search query string
        search_depth: "basic" or "advanced"
        max_results: Maximum number of results to return
    
    Returns:
        Dictionary containing Tavily search results
    """
    api_key = os.getenv("TAVILY_API_KEY")
    
    if not api_key:
        raise ValueError("TAVILY_API_KEY not found in environment variables")
    
    try:
        print(f"Step 2: Calling Tavily API with query: '{query}'...")
        client = TavilyClient(api_key=api_key)
        
        response = client.search(
            query=query,
            search_depth=search_depth,
            max_results=max_results
        )
        
        print(f"✓ Tavily API returned {len(response.get('results', []))} results")
        return response
        
    except Exception as e:
        print(f"ERROR: Tavily API search failed: {str(e)}")
        raise


def filter_and_score_with_openai(results: List[Dict], target_date: str, 
                                  compliance_topics: List[str]) -> List[Dict]:
    """
    Step 4: Filters and scores results using OpenAI API.
    
    Args:
        results: List of search results from Tavily
        target_date: Target date for filtering (YYYY-MM-DD format)
        compliance_topics: List of compliance topics to filter for
    
    Returns:
        List of filtered and scored results
    """
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        raise ValueError("OPENAI_API_KEY not found in environment variables")
    
    if not results:
        return []
    
    try:
        print(f"Step 4: Filtering and scoring {len(results)} results with OpenAI...")
        client = OpenAI(api_key=api_key)
        
        # Prepare topics string - load from JSON if not provided
        if not compliance_topics:
            compliance_topics = load_compliance_topics_from_json()
        topics_str = ", ".join(compliance_topics) if compliance_topics else "banking compliance"
        
        # Process results in batches to avoid token limits
        filtered_results = []
        
        for i, result in enumerate(results, 1):
            # Create prompt for OpenAI to analyze this result
            prompt = f"""Analyze the following search result for banking compliance relevance.

Target Date: {target_date}
Relevant Topics: {topics_str}

Search Result:
Title: {result.get('title', 'N/A')}
URL: {result.get('url', 'N/A')}
Content: {result.get('content', '')[:1000]}

Please provide:
1. Relevance score (0-10, where 10 is highly relevant to banking compliance)
2. Is this related to the specified topics? (yes/no)
3. Key compliance information extracted (2-3 bullet points)
4. Date relevance (is the content from or after {target_date}? yes/no/unknown)

Respond in JSON format:
{{
    "relevance_score": <number 0-10>,
    "is_relevant": <true/false>,
    "key_points": ["point1", "point2", "point3"],
    "date_relevant": <true/false/unknown>
}}"""
            
            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are an expert in banking compliance. Analyze search results and provide structured JSON responses."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"},
                    max_tokens=300
                )
                
                # Parse OpenAI response
                analysis = json.loads(response.choices[0].message.content)
                
                # Only include results that are relevant
                if analysis.get("is_relevant", False):
                    enhanced_result = {
                        "title": result.get("title", ""),
                        "url": result.get("url", ""),
                        "content": result.get("content", "")[:500],  # Truncate for response
                        "relevance_score": analysis.get("relevance_score", 0),
                        "key_points": analysis.get("key_points", []),
                        "date_relevant": analysis.get("date_relevant", "unknown"),
                        "original_score": result.get("score", 0)
                    }
                    filtered_results.append(enhanced_result)
                    print(f"  Result {i}: Score {enhanced_result['relevance_score']}/10 - {'✓ Included' if analysis.get('is_relevant') else '✗ Excluded'}")
                else:
                    print(f"  Result {i}: Excluded (not relevant)")
                    
            except Exception as e:
                print(f"  Result {i}: Error processing - {str(e)}")
                continue
        
        # Sort by relevance score (highest first)
        filtered_results.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        print(f"✓ Filtered to {len(filtered_results)} relevant results")
        return filtered_results
        
    except Exception as e:
        print(f"ERROR: OpenAI filtering failed: {str(e)}")
        raise


def format_response(filtered_results: List[Dict], query: str, target_date: str) -> Dict:
    """
    Step 5: Formats the final response in JSON format.
    
    Args:
        filtered_results: List of filtered and scored results
        query: Original search query
        target_date: Target date used for filtering
    
    Returns:
        Formatted JSON response dictionary
    """
    return {
        "query": query,
        "target_date": target_date,
        "total_results": len(filtered_results),
        "results": filtered_results,
        "timestamp": datetime.now().isoformat()
    }


def search_compliance_info(target_date: str, 
                          compliance_topics: Optional[List[str]] = None,
                          max_results: int = 20) -> Dict:
    """
    Main function that orchestrates all steps.
    
    Args:
        target_date: Date to search from (YYYY-MM-DD format)
        compliance_topics: List of compliance topics (default: private banking, compliance)
        max_results: Maximum number of results from Tavily
    
    Returns:
        JSON formatted response with filtered and scored results
    """
    print("="*80)
    print("COMPLIANCE RESEARCHER - Main Program")
    print("="*80)
    
    # Step 1: Prepare search query
    print("\nStep 1: Preparing search query...")
    if compliance_topics is None:
        compliance_topics = load_compliance_topics_from_json()
    
    topics_query = " OR ".join(compliance_topics)
    query = f"banking compliance {topics_query} after {target_date}"
    print(f"✓ Query prepared: '{query}'")
    
    # Step 2: Call Tavily API
    tavily_response = search_tavily(query, search_depth="advanced", max_results=max_results)
    tavily_results = tavily_response.get('results', [])
    
    if not tavily_results:
        print("No results found from Tavily API")
        return format_response([], query, target_date)
    
    # Step 3: Results are already in JSON format from Tavily
    print(f"\nStep 3: Tavily returned {len(tavily_results)} results in JSON format")
    
    # Step 4: Filter and score with OpenAI
    filtered_results = filter_and_score_with_openai(tavily_results, target_date, compliance_topics)
    
    # Step 5: Format and return response
    print("\nStep 5: Formatting final JSON response...")
    response = format_response(filtered_results, query, target_date)
    print(f"✓ Returning {len(filtered_results)} filtered results")
    
    print("\n" + "="*80)
    print("Process completed successfully!")
    print("="*80)
    
    return response


def main():
    """
    Main entry point for testing the program.
    """
    # Example usage
    target_date = "2024-01-01"
    compliance_topics = ["private banking", "AML compliance", "regulatory updates"]
    
    try:
        results = search_compliance_info(
            target_date=target_date,
            compliance_topics=compliance_topics,
            max_results=10
        )
        
        # Print formatted JSON
        print("\n" + "="*80)
        print("FINAL RESULTS (JSON)")
        print("="*80)
        print(json.dumps(results, indent=2))
        
        return results
        
    except Exception as e:
        print(f"\nFATAL ERROR: {str(e)}")
        raise


if __name__ == "__main__":
    main()

