"""
Product search tools for Amazon automation using LangGraph.
"""

import json
from typing import Dict, Any, List
from langchain_core.tools import tool
from playwright_utils import AmazonAutomation, AmazonProductSearch


@tool
def search_amazon_products(query: str, max_results: int = 5) -> str:
    """Search Amazon for products using natural language.
    
    Args:
        query: Natural language search query (e.g., "I want new spoons", "wireless mouse")
        max_results: Maximum number of results to return (default: 5)
    
    Returns:
        String with formatted search results or error message.
    """
    try:
        # Create automation and search instances
        automation = AmazonAutomation()
        search = AmazonProductSearch(automation)
        
        # Perform natural language search
        results = search.search_natural_language(query, max_results, headful=True)
        
        if not results["success"]:
            return f"❌ Search failed: {results.get('error', 'Unknown error')}"
        
        # Format results for display
        formatted_results = search.format_results_for_display(results)
        return formatted_results
        
    except Exception as e:
        return f"❌ Search error: {str(e)}"


@tool
def get_product_details(query: str, product_index: int = 1) -> str:
    """Get detailed information about a specific product by navigating to its product page.
    This includes full description, features, recent reviews, and more detailed info.
    
    Args:
        query: The same search query used before
        product_index: Which product to get details for (1-based index)
    
    Returns:
        String with comprehensive product information or error message.
    """
    try:
        # Create automation and search instances
        automation = AmazonAutomation()
        search = AmazonProductSearch(automation)
        
        # Perform search to get product URL
        results = search.search_natural_language(query, max_results=10, headful=False)
        
        if not results["success"]:
            return f"❌ Search failed: {results.get('error', 'Unknown error')}"
        
        # Check if product index is valid
        if product_index < 1 or product_index > len(results["results"]):
            return f"❌ Invalid product index. Please choose between 1 and {len(results['results'])}"
        
        # Get the specific product URL
        product = results["results"][product_index - 1]
        
        if not product.get('product_url'):
            return f"❌ No product URL found for product #{product_index}"
        
        # Get detailed info by navigating to product page
        detailed_result = search.get_detailed_product_info(product['product_url'], headful=False)
        
        if not detailed_result["success"]:
            return f"❌ Failed to get detailed info: {detailed_result.get('error', 'Unknown error')}"
        
        # Format comprehensive product information
        info = detailed_result["detailed_info"]
        details = []
        details.append(f"🔍 Detailed Product Information #{product_index}")
        details.append("=" * 50)
        
        if info["title"]:
            details.append(f"📝 Title: {info['title']}")
        
        if info["price"]:
            details.append(f"💰 Price: {info['price']}")
        
        if info["rating"] and info["num_reviews"]:
            stars = "⭐" * int(info["rating"])
            details.append(f"⭐ Rating: {stars} {info['rating']}/5 ({info['num_reviews']:,} reviews)")
        
        if info["stock_status"]:
            details.append(f"📦 Stock: {info['stock_status']}")
        
        if info["features"]:
            details.append(f"\n🔸 Key Features:")
            for feature in info["features"]:
                details.append(f"  • {feature}")
        
        if info["recent_reviews"]:
            details.append(f"\n💬 Recent Customer Reviews:")
            for i, review in enumerate(info["recent_reviews"], 1):
                details.append(f"  {i}. \"{review}\"")
        
        if info["images"]:
            details.append(f"\n🖼️  Product Images: {len(info['images'])} available")
        
        details.append(f"\n🔗 Product URL: {detailed_result['product_url']}")
        
        return "\n".join(details)
        
    except Exception as e:
        return f"❌ Error getting detailed product info: {str(e)}"


@tool
def add_product_to_cart(query: str, product_index: int = 1, quantity: int = 1) -> str:
    """Add a specific product from search results to cart.
    
    Args:
        query: The same search query used before
        product_index: Which product to add (1-based index)
        quantity: How many to add to cart (default: 1)
    
    Returns:
        String describing the result of adding to cart.
    """
    try:
        # Create automation and search instances
        automation = AmazonAutomation()
        search = AmazonProductSearch(automation)
        
        # Perform search to get product URL
        results = search.search_natural_language(query, max_results=10, headful=False)
        
        if not results["success"]:
            return f"❌ Search failed: {results.get('error', 'Unknown error')}"
        
        # Check if product index is valid
        if product_index < 1 or product_index > len(results["results"]):
            return f"❌ Invalid product index. Please choose between 1 and {len(results['results'])}"
        
        # Get the specific product
        product = results["results"][product_index - 1]
        
        if not product.get('product_url'):
            return f"❌ No product URL found for product #{product_index}"
        
        # Add to cart (user wants to see this action!)
        cart_result = search.add_to_cart(product['product_url'], quantity, headful=True)
        
        if cart_result["success"]:
            return f"✅ Added {quantity}x '{product['title'][:50]}...' to cart"
        else:
            return f"❌ Failed to add to cart: {cart_result.get('error', 'Unknown error')}"
        
    except Exception as e:
        return f"❌ Error adding to cart: {str(e)}"


@tool
def extract_search_terms(natural_query: str) -> str:
    """Extract clean search terms from natural language query.
    
    Args:
        natural_query: Natural language query (e.g., "I want new spoons")
    
    Returns:
        String with extracted search terms.
    """
    try:
        # Create automation and search instances
        automation = AmazonAutomation()
        search = AmazonProductSearch(automation)
        
        # Extract search terms
        search_terms = search.extract_search_terms(natural_query)
        
        return f"Original: '{natural_query}'\nExtracted: '{search_terms}'"
        
    except Exception as e:
        return f"❌ Error extracting search terms: {str(e)}"


# List of all product search tools for the agent
PRODUCT_SEARCH_TOOLS = [
    search_amazon_products,
    get_product_details,
    add_product_to_cart,
    extract_search_terms
]


if __name__ == "__main__":
    # Simple test of the tools
    print("=== Product Search Tools Test ===")
    print("Available tools:")
    for tool in PRODUCT_SEARCH_TOOLS:
        print(f"  - {tool.name}: {tool.description}")
    
    # Test search
    print("\n=== Testing Search ===")
    result = search_amazon_products.invoke({"query": "wireless mouse", "max_results": 3})
    print(result) 