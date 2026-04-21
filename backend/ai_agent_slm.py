#!/usr/bin/env python3
"""
Intelligent SLM Agent - Uses a local Small Language Model to make autonomous decisions

This agent:
1. Downloads and runs a Small Language Model locally (Ollama)
2. Makes intelligent decisions about what to search
3. Learns from results and adapts behavior
4. Runs completely offline (no API keys needed)

Prerequisites:
    1. Install Ollama: https://ollama.ai/download
    2. Download a model: ollama pull llama3.2:1b
    3. Install requirements: pip install langchain langchain-community

Usage:
    # Run with default model (llama3.2:1b - 1.3GB)
    python ai_agent_slm.py
    
    # Run with different model
    python ai_agent_slm.py --model phi3:mini
    
    # Run for specific number of iterations
    python ai_agent_slm.py --iterations 10
    
    # Verbose mode (see AI thinking)
    python ai_agent_slm.py --verbose
"""

import argparse
import json
import time
import urllib.request
from datetime import datetime
from typing import List, Dict, Any

# ============================================================================
# Check if Ollama is available
# ============================================================================

def check_ollama():
    """Check if Ollama is installed and running"""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags")
        with urllib.request.urlopen(req, timeout=2) as resp:
            data = json.loads(resp.read().decode())
            return True, data.get("models", [])
    except Exception as e:
        return False, []

def check_langchain():
    """Check if LangChain is installed"""
    try:
        import langchain
        from langchain_community.llms import Ollama
        return True
    except ImportError:
        return False

# ============================================================================
# SLM Agent Class
# ============================================================================

class IntelligentSLMAgent:
    """
    An autonomous AI agent powered by a local Small Language Model
    """
    
    def __init__(self, model_name="llama3.2:1b", base_url="http://127.0.0.1:8000", verbose=False):
        """
        Initialize the SLM agent
        
        Args:
            model_name: Ollama model to use (e.g., "llama3.2:1b", "phi3:mini")
            base_url: URL of the MCP Research Platform API
            verbose: Show AI thinking process
        """
        self.model_name = model_name
        self.base_url = base_url
        self.verbose = verbose
        self.search_history = []
        self.product_knowledge = []
        
        # Initialize LangChain with Ollama
        try:
            from langchain_community.llms import Ollama
            self.llm = Ollama(model=model_name, base_url="http://localhost:11434")
            print(f"✅ Loaded SLM: {model_name}")
        except Exception as e:
            print(f"❌ Failed to load SLM: {e}")
            raise
    
    def think(self, prompt: str) -> str:
        """
        Ask the SLM to think and generate a response
        
        Args:
            prompt: The question or instruction for the SLM
            
        Returns:
            The SLM's response
        """
        if self.verbose:
            print(f"\n🧠 AI Thinking...")
            print(f"   Prompt: {prompt[:100]}...")
        
        try:
            response = self.llm.invoke(prompt)
            
            if self.verbose:
                print(f"   Response: {response[:100]}...")
            
            return response.strip()
        except Exception as e:
            print(f"❌ Thinking error: {e}")
            return ""
    
    def decide_next_search(self) -> str:
        """
        Use SLM to decide what to search for next
        
        Returns:
            A search query string
        """
        # Build context from history
        context = ""
        if self.search_history:
            recent = self.search_history[-3:]  # Last 3 searches
            context = "Previous searches:\n"
            for search in recent:
                context += f"- '{search['query']}' found {search['results_count']} products\n"
        
        # Build knowledge from products seen
        categories_seen = set()
        if self.product_knowledge:
            for product in self.product_knowledge[-10:]:  # Last 10 products
                categories_seen.add(product.get('category', ''))
        
        if categories_seen:
            context += f"\nCategories explored: {', '.join(categories_seen)}\n"
        
        # Ask SLM to decide
        prompt = f"""You are an AI shopping assistant exploring an e-commerce platform.

{context}

The platform has products in these categories: Electronics, Furniture, Kitchen, Sports, Food.

Your task: Decide what to search for next. Be creative and explore different categories.

Rules:
1. Return ONLY a short search query (1-3 words)
2. Don't repeat recent searches
3. Explore different product categories
4. Think like a real customer

Search query:"""
        
        query = self.think(prompt)
        
        # Clean up the response (sometimes SLM adds extra text)
        query = query.split('\n')[0].strip('"').strip("'").strip()
        
        # Fallback if SLM returns empty or too long
        if not query or len(query) > 30:
            fallback_queries = ["laptop", "chair", "coffee", "yoga mat", "headphones"]
            query = fallback_queries[len(self.search_history) % len(fallback_queries)]
        
        return query
    
    def analyze_results(self, query: str, results: List[Dict]) -> str:
        """
        Use SLM to analyze search results and generate insights
        
        Args:
            query: The search query used
            results: List of product results
            
        Returns:
            Analysis text
        """
        if not results:
            return "No products found"
        
        # Summarize results
        products_summary = []
        for p in results[:3]:
            products_summary.append(f"- {p['name']} (${p['price']}, {p['category']})")
        
        prompt = f"""You searched for "{query}" and found {len(results)} products:

{chr(10).join(products_summary)}

Provide a brief 1-sentence analysis of these results.

Analysis:"""
        
        analysis = self.think(prompt)
        return analysis.split('\n')[0]  # First line only
    
    def generate_feedback(self) -> Dict[str, str]:
        """
        Use SLM to generate intelligent feedback based on experience
        
        Returns:
            Dict with 'name' and 'message'
        """
        # Summarize experience
        total_searches = len(self.search_history)
        total_products = len(self.product_knowledge)
        
        prompt = f"""You are an AI agent that has been exploring an e-commerce platform.

Your experience:
- Performed {total_searches} searches
- Discovered {total_products} products
- Explored categories: {', '.join(set(p.get('category', '') for p in self.product_knowledge[:10]))}

Write a brief, natural feedback message (1-2 sentences) about your experience.
Be specific and mention what you found interesting.

Feedback:"""
        
        message = self.think(prompt)
        
        return {
            "name": f"SLM-Agent-{self.model_name.split(':')[0]}",
            "message": message[:200]  # Limit length
        }
    
    def api_post(self, path: str, body: dict) -> dict:
        """Make POST request to API"""
        try:
            data = json.dumps(body).encode()
            req = urllib.request.Request(
                f"{self.base_url}{path}",
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                return json.loads(resp.read().decode())
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def run(self, iterations=10):
        """
        Run the autonomous agent for specified iterations
        
        Args:
            iterations: Number of search cycles to perform
        """
        print(f"""
╔══════════════════════════════════════════════════════════════╗
║          🤖 INTELLIGENT SLM AGENT - RUNNING                  ║
║                                                              ║
║  Model: {self.model_name:30s}                      ║
║  Iterations: {iterations:10d}                                      ║
║  Mode: Autonomous (AI makes all decisions)                   ║
║                                                              ║
║  Press Ctrl+C to stop                                        ║
╚══════════════════════════════════════════════════════════════╝
""")
        
        try:
            for i in range(1, iterations + 1):
                timestamp = datetime.now().strftime("%H:%M:%S")
                print(f"\n{'='*60}")
                print(f"[{timestamp}] Iteration {i}/{iterations}")
                print(f"{'='*60}")
                
                # Step 1: AI decides what to search
                print("\n🤔 AI is thinking about what to search...")
                query = self.decide_next_search()
                print(f"✅ AI decided to search: '{query}'")
                
                # Step 2: Perform search
                print(f"\n🔍 Searching for '{query}'...")
                result = self.api_post("/api/search", {"query": query})
                
                if result.get("success"):
                    matches = result["result"]["matches"]
                    print(f"✅ Found {len(matches)} product(s)")
                    
                    # Show results
                    for idx, p in enumerate(matches[:3], 1):
                        print(f"   {idx}. {p['name']} - ${p['price']} ({p['category']})")
                    
                    if len(matches) > 3:
                        print(f"   ... and {len(matches) - 3} more")
                    
                    # Store in memory
                    self.search_history.append({
                        "query": query,
                        "results_count": len(matches),
                        "timestamp": timestamp
                    })
                    self.product_knowledge.extend(matches)
                    
                    # Step 3: AI analyzes results
                    if matches:
                        print(f"\n💭 AI analyzing results...")
                        analysis = self.analyze_results(query, matches)
                        print(f"   Analysis: {analysis}")
                else:
                    print(f"❌ Search failed: {result.get('error')}")
                
                # Step 4: Occasionally submit feedback (every 5 iterations)
                if i % 5 == 0:
                    print(f"\n💬 AI generating feedback...")
                    feedback = self.generate_feedback()
                    
                    feedback_result = self.api_post("/api/feedback", feedback)
                    if feedback_result.get("success"):
                        print(f"✅ Feedback submitted: {feedback['message'][:80]}...")
                
                # Wait before next iteration
                if i < iterations:
                    wait_time = 3
                    print(f"\n⏳ Waiting {wait_time} seconds before next iteration...")
                    time.sleep(wait_time)
        
        except KeyboardInterrupt:
            print(f"\n\n⛔ Stopped by user after {i} iterations")
        
        # Final summary
        print(f"""
╔══════════════════════════════════════════════════════════════╗
║                    📊 SESSION SUMMARY                        ║
╠══════════════════════════════════════════════════════════════╣
║  Total Searches: {len(self.search_history):10d}                                ║
║  Products Discovered: {len(self.product_knowledge):10d}                         ║
║  Unique Queries: {len(set(s['query'] for s in self.search_history)):10d}                             ║
║  Model Used: {self.model_name:30s}              ║
╚══════════════════════════════════════════════════════════════╝

🎯 Queries used by AI:
""")
        for search in self.search_history:
            print(f"   - '{search['query']}' → {search['results_count']} results")
        
        print(f"""
💡 Check the frontend to see all AI actions!
   http://127.0.0.1:8000 → 📋 Call Logs
""")

# ============================================================================
# Main
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Intelligent SLM Agent - Autonomous AI shopping assistant"
    )
    parser.add_argument(
        "--model",
        default="llama3.2:1b",
        help="Ollama model to use (default: llama3.2:1b)"
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=10,
        help="Number of search iterations (default: 10)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show AI thinking process"
    )
    
    args = parser.parse_args()
    
    # Check prerequisites
    print("🔍 Checking prerequisites...")
    
    # Check Ollama
    ollama_ok, models = check_ollama()
    if not ollama_ok:
        print("""
❌ Ollama is not running!

Please install and start Ollama:
1. Download: https://ollama.ai/download
2. Install Ollama
3. Open terminal and run: ollama pull llama3.2:1b
4. Ollama will start automatically

Then run this script again.
""")
        return
    
    print(f"✅ Ollama is running")
    print(f"   Available models: {', '.join([m['name'] for m in models]) if models else 'None'}")
    
    # Check if requested model is available
    model_names = [m['name'] for m in models]
    
    # Handle both "tinyllama" and "tinyllama:latest" formats
    model_found = False
    actual_model_name = args.model
    
    if args.model in model_names:
        model_found = True
    elif f"{args.model}:latest" in model_names:
        model_found = True
        actual_model_name = f"{args.model}:latest"
    elif any(m.startswith(f"{args.model}:") for m in model_names):
        # Find the matching model with tag
        for m in model_names:
            if m.startswith(f"{args.model}:"):
                model_found = True
                actual_model_name = m
                break
    
    if not model_found:
        print(f"""
⚠️  Model '{args.model}' not found!

Available models: {', '.join(model_names) if model_names else 'None'}

To download the model, run:
    ollama pull {args.model}

Or use an available model with --model flag.
""")
        return
    
    # Check LangChain
    if not check_langchain():
        print("""
❌ LangChain is not installed!

Please install it:
    pip install langchain langchain-community

Then run this script again.
""")
        return
    
    print(f"✅ LangChain is installed")
    
    # Check API connection
    print("\n🔌 Testing connection to MCP Research Platform...")
    try:
        req = urllib.request.Request("http://127.0.0.1:8000/api/stats")
        with urllib.request.urlopen(req, timeout=2) as resp:
            json.loads(resp.read().decode())
        print("✅ Connected to platform")
    except Exception as e:
        print(f"""
❌ Cannot connect to MCP Research Platform!

Please start the server first:
    cd backend
    uvicorn main:app --reload --port 8000

Then run this script again.
""")
        return
    
    print("\n" + "="*60)
    print("🚀 All prerequisites met! Starting intelligent agent...")
    print("="*60)
    
    # Create and run agent
    agent = IntelligentSLMAgent(
        model_name=actual_model_name,
        verbose=args.verbose
    )
    
    agent.run(iterations=args.iterations)

if __name__ == "__main__":
    main()
