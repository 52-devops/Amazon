"""
Cart management tools for Amazon automation.
These tools focus purely on cart operations without re-searching.
"""

from typing import Dict, Any
from langchain_core.tools import tool
from playwright_utils import AmazonAutomation


@tool
def add_to_cart_by_url(product_url: str, quantity: int = 1) -> str:
    """Add a product to cart using its direct Amazon URL.
    
    Args:
        product_url: Direct Amazon product URL
        quantity: How many to add (default: 1)
    
    Returns:
        String describing the result of adding to cart.
    """
    try:
        automation = AmazonAutomation()
        
        # Use the existing add_to_cart method with direct URL
        from playwright_utils import AmazonProductSearch
        search = AmazonProductSearch(automation)
        
        result = search.add_to_cart(product_url, quantity, headful=True)
        
        if result["success"]:
            return f"✅ Successfully added {quantity} item(s) to your cart!"
        else:
            return f"❌ Failed to add to cart: {result.get('error', 'Unknown error')}"
            
    except Exception as e:
        return f"❌ Cart error: {str(e)}"


@tool
def view_cart() -> str:
    """View the current contents of the Amazon cart.
    
    Returns:
        String with current cart contents or error message.
    """
    try:
        automation = AmazonAutomation()
        
        # Create browser context to view cart
        search_context = automation.create_search_context(headful=True)
        if not search_context:
            return "❌ Failed to access cart - please check your login status"
        
        playwright, browser, page = search_context
        
        try:
            # Navigate to cart
            print("Navigating to Amazon cart...")
            page.goto("https://www.amazon.com/gp/cart/view.html", wait_until="domcontentloaded", timeout=15000)
            
            # Wait for cart to load
            import time
            time.sleep(3)
            
            # Check if cart has items
            cart_items = page.query_selector_all('[data-name="Active Items"] .sc-list-item')
            
            if not cart_items:
                return "🛒 Your cart is empty"
            
            # Extract cart item details
            cart_contents = []
            cart_contents.append(f"🛒 Your Amazon Cart ({len(cart_items)} items):")
            cart_contents.append("─" * 50)
            
            for i, item in enumerate(cart_items[:10], 1):  # Show first 10 items
                try:
                    # Get product title
                    title_element = item.query_selector('[data-feature-id="item-main-content"] span span')
                    title = title_element.inner_text().strip() if title_element else "Unknown product"
                    
                    # Get price
                    price_element = item.query_selector('.sc-price')
                    price = price_element.inner_text().strip() if price_element else "Price not found"
                    
                    # Get quantity
                    qty_element = item.query_selector('select[name="quantity"] option[selected]')
                    if not qty_element:
                        qty_element = item.query_selector('input[name="quantityBox"]')
                    quantity = qty_element.get_attribute('value') if qty_element else "1"
                    
                    cart_contents.append(f"{i}. {title[:60]}...")
                    cart_contents.append(f"   Quantity: {quantity} | Price: {price}")
                    cart_contents.append("")
                    
                except Exception as e:
                    cart_contents.append(f"{i}. Error reading item details")
            
            return "\n".join(cart_contents)
            
        except Exception as e:
            return f"❌ Could not access cart: {str(e)}"
        finally:
            try:
                browser.close()
                playwright.stop()
            except:
                pass
                
    except Exception as e:
        return f"❌ Cart viewing error: {str(e)}"


@tool 
def quick_add_last_viewed_product() -> str:
    """Add the most recently viewed product to cart (if any).
    
    Returns:
        String describing the result.
    """
    try:
        # This would require tracking recently viewed products in session
        # For now, provide helpful guidance
        return "💡 To add a product to cart, I need either:\n" \
               "• The product URL from a recent search\n" \
               "• You can say 'add product #2' referring to search results\n" \
               "• Or provide a specific Amazon product link"
               
    except Exception as e:
        return f"❌ Error: {str(e)}"


# List of all cart tools
CART_TOOLS = [
    add_to_cart_by_url,
    view_cart,
    quick_add_last_viewed_product
]


if __name__ == "__main__":
    # Simple test
    print("=== Cart Tools Test ===")
    print("Available cart tools:")
    for tool in CART_TOOLS:
        print(f"  - {tool.name}: {tool.description}") 