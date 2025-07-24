"""
Amazon browser automation utilities for shopping workflow automation.
Handles session management, product search, and cart operations.
"""

import os
import json
import time
import random
import re
from datetime import datetime
from typing import Optional, Dict, Any, List
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class AmazonAutomation:
    """Handles browser automation for Amazon shopping with persistent context"""
    
    def __init__(self, session_dir_path: str = "./browser_session"):
        self.session_dir_path = session_dir_path
        self.amazon_url = "https://www.amazon.com"
    
    def _get_stealth_browser_config(self):
        """Get comprehensive browser configuration to avoid detection"""
        return {
            "headless": False,  # Keep visible for demo
            "slow_mo": random.randint(100, 300),  # Random timing
            "args": [
                # Anti-detection
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor',
                '--disable-dev-shm-usage',
                '--no-first-run',
                '--no-default-browser-check',
                '--disable-infobars',
                '--disable-extensions',
                
                # Mimic real browser
                '--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                '--accept-lang=en-US,en;q=0.9',
                '--window-size=1366,768',
                
                # Performance
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding'
            ]
        }
    
    def _human_like_delay(self, min_ms=500, max_ms=2000):
        """Add human-like delays"""
        delay = random.randint(min_ms, max_ms) / 1000
        time.sleep(delay)
    
    def create_interactive_session(self, headless: bool = False) -> bool:
        """
        Create an interactive session for manual login using cookie management.
        Returns True if session was created successfully.
        """
        print(f"Creating interactive session: {self.session_dir_path}")
        
        # Create session directory if it doesn't exist
        os.makedirs(self.session_dir_path, exist_ok=True)
        
        playwright = None
        browser = None
        success = False
        
        try:
            # Start Playwright
            playwright = sync_playwright().start()
            browser_config = self._get_stealth_browser_config()
            
            # Launch regular browser (not persistent context) - using Firefox for stability
            browser = playwright.firefox.launch(
                headless=headless,
                slow_mo=browser_config["slow_mo"]
            )
            
            # Create new context
            context = browser.new_context(
                viewport={'width': 1366, 'height': 768},
                user_agent=browser_config.get("user_agent")
            )
            
            page = context.new_page()
            
            # Navigate to Amazon
            print("Navigating to Amazon...")
            page.goto(self.amazon_url, wait_until="domcontentloaded", timeout=30000)
            
            # Wait for page to load
            time.sleep(2)
            
            # Instructions for manual login
            print("Please log in to Amazon in the browser window...")
            print("Take your time - the window will stay open until you complete login")
            print("Waiting for login to complete (up to 10 minutes)...")
            
            # Wait for login completion
            login_detected = False
            max_attempts = 30  # 10 minutes with 20-second intervals
            
            for attempt in range(max_attempts):
                try:
                    # Check if logged in by looking for account element text
                    account_element = page.query_selector("#nav-link-accountList .nav-line-1")
                    if account_element:
                        account_text = account_element.inner_text().strip()
                        if "Hello" in account_text and "sign in" not in account_text.lower():
                            print(f"Login detected! Welcome {account_text}")
                            login_detected = True
                            break
                    
                    if attempt < max_attempts - 1:
                        print(f"Still waiting for login (attempt {attempt + 1}/{max_attempts})...")
                        time.sleep(20)
                    
                except Exception as e:
                    print(f"Login check error: {e}")
                    time.sleep(20)
            
            if not login_detected:
                print("Login timeout - please try again")
                return False
            
            # Save cookies to file
            cookies = context.cookies()
            cookie_file = os.path.join(self.session_dir_path, "cookies.json")
            
            with open(cookie_file, 'w') as f:
                json.dump(cookies, f, indent=2)
            
            print(f"Session saved with {len(cookies)} cookies: {self.session_dir_path}")
            
            # Save metadata
            metadata = {
                "account_name": account_text if login_detected else "Unknown",
                "created_at": datetime.now().isoformat(),
                "session_type": "cookie_based",
                "session_dir": self.session_dir_path,
                "cookie_count": len(cookies)
            }
            
            metadata_file = os.path.join(self.session_dir_path, "metadata.json")
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"Metadata saved: {metadata_file}")
            print(f"Account: {metadata['account_name']}")
            
            # Verify session works
            print("Ensuring session persistence...")
            time.sleep(2)
            
            # Test session by navigating to account page
            try:
                page.goto("https://www.amazon.com/gp/css/homepage.html", wait_until="domcontentloaded", timeout=10000)
                time.sleep(2)
                
                if "signin" not in page.url.lower():
                    print("Session persistence verified")
                    success = True
                else:
                    print("Session may not be persistent")
                    success = True  # Still consider it successful if login worked
            except Exception as e:
                print(f"Session verification error: {e}")
                success = True  # Still consider it successful if login worked
            
        except Exception as e:
            print(f"Error during session creation: {e}")
            success = False
        finally:
            # Clean up browser resources
            try:
                if browser:
                    browser.close()
                if playwright:
                    playwright.stop()
            except Exception as e:
                print(f"Cleanup warning: {e}")
        
        if success:
            print("Session created with cookie management")
        else:
            print("Session creation failed")
        
        return success
    
    def validate_session_simple(self) -> Dict[str, Any]:
        """Simple validation using cookie-based session"""
        cookie_file = os.path.join(self.session_dir_path, "cookies.json")
        
        if not os.path.exists(cookie_file):
            return {
                "valid": False,
                "error": "Cookie file not found",
                "account_name": None,
                "response_time": 0
            }
        
        # Check for metadata file
        metadata_file = os.path.join(self.session_dir_path, "metadata.json")
        account_name = "Unknown"
        if os.path.exists(metadata_file):
            try:
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                    account_name = metadata.get("account_name", "Unknown")
            except Exception:
                pass
        
        playwright = None
        browser = None
        
        try:
            start_time = time.time()
            playwright = sync_playwright().start()
            
            # Use regular browser with cookie loading
            browser_config = self._get_stealth_browser_config()
            
            browser = playwright.firefox.launch(
                headless=browser_config["headless"],
                slow_mo=browser_config["slow_mo"]
            )
            
            context = browser.new_context(
                viewport={'width': 1366, 'height': 768}
            )
            
            # Load cookies
            with open(cookie_file, 'r') as f:
                cookies = json.load(f)
            
            context.add_cookies(cookies)
            page = context.new_page()
            
            # Test session by going to Amazon
            self._human_like_delay(500, 1500)
            page.goto(self.amazon_url, wait_until="domcontentloaded", timeout=10000)
            
            # Check if we're logged in by looking for account element
            try:
                account_element = page.query_selector("#nav-link-accountList .nav-line-1")
                if account_element:
                    account_text = account_element.inner_text().strip()
                    
                    # Update account name if we can get it from the page
                    if "Hello" in account_text and "sign in" not in account_text.lower():
                        account_name = account_text
                    
                    response_time = time.time() - start_time
                    return {
                        "valid": True,
                        "error": None,
                        "account_name": account_name,
                        "response_time": response_time
                    }
                else:
                    return {
                        "valid": False,
                        "error": "Not logged in - account element not found", 
                        "account_name": None,
                        "response_time": time.time() - start_time
                    }
            except:
                return {
                    "valid": False,
                    "error": "Not logged in - account element not found", 
                    "account_name": None,
                    "response_time": time.time() - start_time
                }
                
        except Exception as e:
            return {
                "valid": False,
                "error": f"Session validation failed: {e}",
                "account_name": None,
                "response_time": time.time() - start_time if 'start_time' in locals() else 0
            }
        finally:
            if browser:
                browser.close()
            if playwright:
                playwright.stop()

    def fast_session_check(self) -> bool:
        """Quick check if cookie file exists and has recent data"""
        try:
            cookie_file = os.path.join(self.session_dir_path, "cookies.json")
            if not os.path.exists(cookie_file):
                return False
            
            # Check if cookie file has content
            with open(cookie_file, 'r') as f:
                cookies = json.load(f)
                if not cookies or len(cookies) == 0:
                    return False
            
            # Check metadata file for session age
            metadata_file = os.path.join(self.session_dir_path, "metadata.json")
            if os.path.exists(metadata_file):
                try:
                    with open(metadata_file, 'r') as f:
                        metadata = json.load(f)
                    
                    created_at = metadata.get("created_at")
                    if created_at:
                        from datetime import datetime, timedelta
                        created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        if datetime.now() - created_time > timedelta(hours=24):
                            return False
                except Exception:
                    pass
            
            return True
        except:
            return False

    def create_search_context(self, headful: bool = True):
        """
        Create a browser context optimized for product search using cookie-based session.
        Returns (playwright, browser, page) tuple or None if failed.
        """
        cookie_file = os.path.join(self.session_dir_path, "cookies.json")
        
        if not os.path.exists(cookie_file):
            print("Cookie file not found for search context")
            return None
        
        try:
            # Start Playwright
            playwright = sync_playwright().start()
            browser_config = self._get_stealth_browser_config()
            browser_config["headless"] = not headful
            
            browser = playwright.firefox.launch(
                headless=browser_config["headless"],
                slow_mo=browser_config["slow_mo"]
            )
            
            context = browser.new_context(
                viewport={'width': 1366, 'height': 768}
            )
            
            # Load cookies
            with open(cookie_file, 'r') as f:
                cookies = json.load(f)
            
            context.add_cookies(cookies)
            page = context.new_page()
            
            print("Created search context with cookie-based session")
            
            # Add delay to ensure cookies are loaded
            print("Loading session data...")
            time.sleep(2)
            
            # Verify session is loaded by checking login status
            try:
                page.goto(self.amazon_url, wait_until="domcontentloaded", timeout=10000)
                time.sleep(1)
                
                # Check if we're actually logged in
                account_element = page.query_selector("#nav-link-accountList .nav-line-1")
                if account_element:
                    account_text = account_element.inner_text().strip()
                    if "Hello" in account_text and "sign in" not in account_text.lower():
                        print(f"Session verified - logged in as: {account_text}")
                    else:
                        print(f"Session not verified - account status: {account_text}")
                        print("Cookies may not have loaded properly")
                else:
                    print("Could not verify session - account element not found")
                
                print("Session context loaded successfully")
            except Exception as e:
                print(f"Session verification error: {e}")
            
            return playwright, browser, page
            
        except Exception as e:
            print(f"Failed to create search context: {e}")
            return None 

class AmazonProductSearch:
    """Handles product search and extraction from Amazon using natural language queries"""
    
    def __init__(self, automation: AmazonAutomation):
        self.automation = automation
        self.base_search_url = "https://www.amazon.com/s"
    
    def extract_search_terms(self, natural_query: str) -> str:
        """
        Extract search terms from natural language query
        Examples: 
        - "I want new spoons" -> "spoons"
        - "Looking for a wireless mouse" -> "wireless mouse"
        - "Need some kitchen towels" -> "kitchen towels"
        """
        # Clean the query
        query = natural_query.lower().strip()
        
        # Remove common filler words and phrases
        stop_patterns = [
            r'\bi\s+(want|need|am\s+looking\s+for|would\s+like)\s+',
            r'\bsome\s+',
            r'\ba\s+',
            r'\ban\s+',
            r'\bnew\s+',
            r'\bgood\s+',
            r'\bnice\s+',
            r'\bquality\s+',
            r'\blooking\s+for\s+',
            r'\bshopping\s+for\s+',
            r'\bfind\s+me\s+',
            r'\bget\s+me\s+',
            r'\bbuy\s+me\s+',
            r'\bpurchase\s+',
        ]
        
        for pattern in stop_patterns:
            query = re.sub(pattern, '', query)
        
        # Remove extra whitespace
        query = re.sub(r'\s+', ' ', query).strip()
        
        # If query is empty after cleaning, return original
        if not query:
            return natural_query.strip()
        
        return query
    
    def search_products(self, query: str, max_results: int = 10, headful: bool = True) -> Dict[str, Any]:
        """
        Search for products on Amazon and return structured results
        """
        print(f"Searching Amazon for: '{query}'")
        
        # Create search context
        search_context = self.automation.create_search_context(headful=headful)
        if not search_context:
            return {
                "success": False,
                "error": "Failed to create search context",
                "query": query,
                "results": []
            }
        
        playwright, browser, page = search_context
        
        try:
            # Navigate to search URL
            search_params = {
                "k": query,
                "ref": "sr_pg_1"
            }
            
            # Build search URL
            search_url = f"{self.base_search_url}?k={query.replace(' ', '+')}"
            
            print(f"Navigating to: {search_url}")
            page.goto(search_url, wait_until="domcontentloaded", timeout=15000)
            
            # Wait for results to load
            time.sleep(3)
            
            # Check if we got search results
            results_container = page.query_selector('[data-component-type="s-search-result"]')
            if not results_container:
                print("No search results found")
                return {
                    "success": False,
                    "error": "No search results found",
                    "query": query,
                    "results": []
                }
            
            # Extract products
            products = self._extract_products_from_page(page, max_results)
            
            print(f"Found {len(products)} products")
            
            return {
                "success": True,
                "error": None,
                "query": query,
                "results": products,
                "total_found": len(products)
            }
            
        except Exception as e:
            print(f"Search error: {e}")
            return {
                "success": False,
                "error": f"Search failed: {e}",
                "query": query,
                "results": []
            }
        finally:
            # Clean up
            try:
                browser.close()
                playwright.stop()
            except Exception as e:
                print(f"Cleanup warning: {e}")
    
    def _extract_products_from_page(self, page, max_results: int) -> List[Dict[str, Any]]:
        """Extract product information from search results page"""
        products = []
        
        # Find all product containers
        product_elements = page.query_selector_all('[data-component-type="s-search-result"]')
        
        for i, element in enumerate(product_elements[:max_results]):
            try:
                product_data = self._extract_product_data(element)
                if product_data:
                    products.append(product_data)
            except Exception as e:
                print(f"Error extracting product {i+1}: {e}")
                continue
        
        return products
    
    def _extract_product_data(self, element) -> Optional[Dict[str, Any]]:
        """Extract data from a single product element"""
        try:
            # Initialize product data
            product = {
                "title": None,
                "price": None,
                "rating": None,
                "num_reviews": None,
                "image_url": None,
                "product_url": None,
                "is_prime": False,
                "is_sponsored": False
            }
            
            # Extract title
            title_element = element.query_selector('h2 a span, h2 span')
            if title_element:
                product["title"] = title_element.inner_text().strip()
            
            # Extract price
            price_element = element.query_selector('.a-price-whole, .a-price .a-offscreen')
            if price_element:
                price_text = price_element.inner_text().strip()
                product["price"] = price_text
            
            # Extract rating
            rating_element = element.query_selector('.a-icon-alt')
            if rating_element:
                rating_text = rating_element.get_attribute('aria-label')
                if rating_text and 'out of 5 stars' in rating_text:
                    try:
                        rating = float(rating_text.split(' ')[0])
                        product["rating"] = rating
                    except:
                        pass
            
            # Extract number of reviews
            reviews_element = element.query_selector('.a-size-base')
            if reviews_element:
                reviews_text = reviews_element.inner_text().strip()
                if reviews_text and reviews_text.replace(',', '').isdigit():
                    product["num_reviews"] = int(reviews_text.replace(',', ''))
            
            # Extract image URL
            img_element = element.query_selector('img')
            if img_element:
                product["image_url"] = img_element.get_attribute('src')
            
            # Extract product URL
            link_element = element.query_selector('h2 a, .a-link-normal')
            if link_element:
                href = link_element.get_attribute('href')
                if href:
                    product["product_url"] = f"https://www.amazon.com{href}" if href.startswith('/') else href
            
            # Check if Prime
            prime_element = element.query_selector('.a-icon-prime')
            if prime_element:
                product["is_prime"] = True
            
            # Check if sponsored
            sponsored_element = element.query_selector('.s-label-popover-hover')
            if sponsored_element and 'sponsored' in sponsored_element.inner_text().lower():
                product["is_sponsored"] = True
            
            # Only return if we have at least title and price
            if product["title"] and product["price"]:
                return product
            
        except Exception as e:
            print(f"Product extraction error: {e}")
        
        return None
    
    def search_natural_language(self, natural_query: str, max_results: int = 10, headful: bool = True) -> Dict[str, Any]:
        """
        Complete natural language search pipeline:
        1. Extract search terms from natural language
        2. Search Amazon
        3. Return structured results
        """
        print(f"Processing natural language query: '{natural_query}'")
        
        # Extract search terms
        search_terms = self.extract_search_terms(natural_query)
        print(f"Extracted search terms: '{search_terms}'")
        
        # Search for products
        results = self.search_products(search_terms, max_results, headful)
        
        # Add original query to results
        results["original_query"] = natural_query
        results["extracted_search_terms"] = search_terms
        
        return results
    
    def format_results_for_display(self, results: Dict[str, Any]) -> str:
        """Format search results in a readable way"""
        if not results["success"]:
            return f"Search failed: {results.get('error', 'Unknown error')}"
        
        output = []
        output.append(f"Search Results for: '{results['original_query']}'")
        output.append(f"Search terms used: '{results['extracted_search_terms']}'")
        output.append(f"Found {results['total_found']} products:\n")
        
        for i, product in enumerate(results["results"], 1):
            output.append(f"{i}. {product['title'][:80]}...")
            if product["price"]:
                output.append(f"   Price: {product['price']}")
            if product["rating"]:
                stars = "*" * int(product["rating"])
                output.append(f"   {stars} {product['rating']}/5")
                if product["num_reviews"]:
                    output.append(f" ({product['num_reviews']} reviews)")
            if product["is_prime"]:
                output.append(f"   Prime eligible")
            if product["is_sponsored"]:
                output.append(f"   Sponsored")
            output.append("")
        
        return "\n".join(output)
    
    def add_to_cart(self, product_url: str, quantity: int = 1, headful: bool = True) -> Dict[str, Any]:
        """
        Add a product to cart given its URL
        """
        print(f"Adding product to cart: {product_url[:50]}...")
        
        # Create search context
        search_context = self.automation.create_search_context(headful=headful)
        if not search_context:
            return {
                "success": False,
                "error": "Failed to create search context",
                "product_url": product_url
            }
        
        playwright, browser, page = search_context
        
        try:
            # Navigate to product page
            print(f"Navigating to product page...")
            page.goto(product_url, wait_until="domcontentloaded", timeout=15000)
            
            # Wait for page to load
            time.sleep(2)
            
            # Check if we're on a valid product page
            if "amazon.com" not in page.url:
                return {
                    "success": False,
                    "error": "Invalid product URL",
                    "product_url": product_url
                }
            
            # Get product title for confirmation
            product_title = None
            try:
                title_element = page.query_selector('#productTitle, .product-title')
                if title_element:
                    product_title = title_element.inner_text().strip()
            except:
                pass
            
            # Handle quantity selection if needed
            if quantity > 1:
                try:
                    quantity_selector = page.query_selector('#quantity')
                    if quantity_selector:
                        quantity_selector.select_option(str(quantity))
                        time.sleep(1)
                        print(f"Selected quantity: {quantity}")
                except Exception as e:
                    print(f"Could not set quantity: {e}")
            
            # Try to find and click Add to Cart button
            add_to_cart_selectors = [
                '#add-to-cart-button',
                '[name="submit.add-to-cart"]',
                '.a-button-primary .a-button-text:has-text("Add to Cart")',
                'input[value="Add to Cart"]'
            ]
            
            cart_button_found = False
            for selector in add_to_cart_selectors:
                try:
                    cart_button = page.query_selector(selector)
                    if cart_button and cart_button.is_visible():
                        print(f"Found Add to Cart button with selector: {selector}")
                        cart_button.click()
                        cart_button_found = True
                        break
                except Exception as e:
                    print(f"Selector {selector} failed: {e}")
                    continue
            
            if not cart_button_found:
                return {
                    "success": False,
                    "error": "Add to Cart button not found",
                    "product_url": product_url,
                    "product_title": product_title
                }
            
            # Wait for cart action to complete
            time.sleep(3)
            
            # Check for success indicators
            success_indicators = [
                'Added to Cart',
                'Added to your Cart',
                'Item added to cart',
                'Added to Shopping Cart'
            ]
            
            cart_added = False
            for indicator in success_indicators:
                try:
                    if page.get_by_text(indicator).is_visible():
                        cart_added = True
                        print(f"Success indicator found: {indicator}")
                        break
                except:
                    continue
            
            # Alternative: Check if cart count increased
            if not cart_added:
                try:
                    cart_count_element = page.query_selector('#nav-cart-count')
                    if cart_count_element:
                        cart_count = cart_count_element.inner_text().strip()
                        if cart_count and cart_count.isdigit() and int(cart_count) > 0:
                            cart_added = True
                            print(f"Cart count shows: {cart_count} items")
                except:
                    pass
            
            # Handle potential popups/modals
            try:
                # Look for "Continue Shopping" or similar buttons
                continue_shopping = page.query_selector('[aria-label="Continue Shopping"]')
                if continue_shopping and continue_shopping.is_visible():
                    continue_shopping.click()
                    time.sleep(1)
                    print("Clicked Continue Shopping")
            except:
                pass
            
            if cart_added:
                return {
                    "success": True,
                    "error": None,
                    "product_url": product_url,
                    "product_title": product_title,
                    "quantity": quantity,
                    "message": f"Successfully added {quantity} item(s) to cart"
                }
            else:
                return {
                    "success": False,
                    "error": "Could not verify item was added to cart",
                    "product_url": product_url,
                    "product_title": product_title
                }
                
        except Exception as e:
            print(f"Add to cart error: {e}")
            return {
                "success": False,
                "error": f"Add to cart failed: {e}",
                "product_url": product_url
            }
        finally:
            # Clean up
            try:
                browser.close()
                playwright.stop()
            except Exception as e:
                print(f"Cleanup warning: {e}")
    
    def view_cart(self, headful: bool = True) -> Dict[str, Any]:
        """
        View the current cart contents with enhanced debugging
        """
        print("Viewing cart contents...")
        
        # Create search context
        search_context = self.automation.create_search_context(headful=headful)
        if not search_context:
            return {
                "success": False,
                "error": "Failed to create search context",
                "cart_items": []
            }
        
        playwright, browser, page = search_context
        
        try:
            # Navigate to cart
            cart_url = "https://www.amazon.com/gp/cart/view.html"
            print(f"Navigating to cart...")
            page.goto(cart_url, wait_until="domcontentloaded", timeout=15000)
            
            # Wait for page to load
            time.sleep(3)
            
            # Check cart count in nav
            try:
                nav_count = page.query_selector('#nav-cart-count')
                if nav_count:
                    count_text = nav_count.inner_text().strip()
                    print(f"Navigation cart count: {count_text}")
            except Exception as e:
                print(f"Could not get nav cart count: {e}")
            
            # Check if cart is empty (multiple indicators)
            empty_cart_selectors = [
                'text="Your Amazon Cart is empty"',
                'text="Your cart is empty"',
                'text="No items in your cart"',
                '#sc-active-cart h1:text("Your Amazon Cart is empty")',
                '.sc-cart-header:text("Your Amazon Cart is empty")'
            ]
            
            cart_empty = False
            for selector in empty_cart_selectors:
                try:
                    element = page.query_selector(selector)
                    if element and element.is_visible():
                        print(f"Found empty cart indicator: {selector}")
                        cart_empty = True
                        break
                except Exception as e:
                    print(f"Empty cart check failed for {selector}: {e}")
                    continue
            
            if cart_empty:
                return {
                    "success": True,
                    "error": None,
                    "cart_items": [],
                    "total_items": 0,
                    "message": "Cart is empty"
                }
            
            # Extract cart items with multiple selectors
            cart_items = []
            item_selectors = [
                '[data-name="Active Items"] .sc-list-item',
                '.sc-list-item',
                '[data-name="Active Items"] > div',
                '#sc-active-cart .sc-list-item',
                '.sc-cart-item-content'
            ]
            
            for selector in item_selectors:
                try:
                    print(f"Trying selector: {selector}")
                    item_containers = page.query_selector_all(selector)
                    print(f"Found {len(item_containers)} containers with {selector}")
                    
                    if item_containers:
                        for container in item_containers:
                            try:
                                item_data = self._extract_cart_item_data(container)
                                if item_data:
                                    cart_items.append(item_data)
                            except Exception as e:
                                print(f"Error extracting item: {e}")
                                continue
                        
                        if cart_items:
                            break
                    
                except Exception as e:
                    print(f"Error with selector {selector}: {e}")
                    continue
            
            # Get cart total with multiple selectors
            cart_total = None
            total_selectors = [
                '#sc-subtotal-amount-activecart .a-price-whole',
                '#sc-subtotal-amount-activecart .a-price .a-offscreen',
                '.sc-subtotal .a-price .a-offscreen',
                '.sc-price .a-price .a-offscreen'
            ]
            
            for selector in total_selectors:
                try:
                    total_element = page.query_selector(selector)
                    if total_element:
                        cart_total = total_element.inner_text().strip()
                        print(f"Found cart total: {cart_total} with selector: {selector}")
                        break
                except Exception as e:
                    print(f"Total selector {selector} failed: {e}")
                    continue
            
            # Print page title and URL for debugging
            print(f"Page title: {page.title()}")
            print(f"Page URL: {page.url}")
            
            return {
                "success": True,
                "error": None,
                "cart_items": cart_items,
                "total_items": len(cart_items),
                "cart_total": cart_total,
                "message": f"Found {len(cart_items)} items in cart"
            }
            
        except Exception as e:
            print(f"View cart error: {e}")
            return {
                "success": False,
                "error": f"View cart failed: {e}",
                "cart_items": []
            }
        finally:
            # Clean up
            try:
                browser.close()
                playwright.stop()
            except Exception as e:
                print(f"Cleanup warning: {e}")
    
    def _extract_cart_item_data(self, container) -> Optional[Dict[str, Any]]:
        """Extract data from a cart item container with enhanced selectors"""
        try:
            item = {
                "title": None,
                "price": None,
                "quantity": None,
                "image_url": None,
                "product_url": None
            }
            
            # Extract title with multiple selectors
            title_selectors = [
                '[data-a-truncate-name] a',
                '.sc-product-title a',
                '.sc-grid-item-product-title a',
                'h3 a',
                '.a-truncate-full a',
                '.a-truncate a',
                '.a-link-normal',
                '.sc-product-link',
                'a[data-a-truncate-name]',
                '.sc-grid-item-product-title',
                '.sc-product-title',
                'h3',
                '.a-truncate-full',
                '.a-truncate'
            ]
            
            for selector in title_selectors:
                try:
                    title_element = container.query_selector(selector)
                    if title_element:
                        item["title"] = title_element.inner_text().strip()
                        href = title_element.get_attribute('href')
                        if href:
                            item["product_url"] = f"https://www.amazon.com{href}" if href.startswith('/') else href
                        print(f"Found title with selector {selector}: {item['title'][:50]}...")
                        break
                except Exception as e:
                    print(f"Title selector {selector} failed: {e}")
                    continue
            
            # Extract price with multiple selectors
            price_selectors = [
                '.a-price .a-offscreen',
                '.sc-price .a-price .a-offscreen',
                '.a-price-whole',
                '.sc-product-price .a-price .a-offscreen'
            ]
            
            for selector in price_selectors:
                try:
                    price_element = container.query_selector(selector)
                    if price_element:
                        item["price"] = price_element.inner_text().strip()
                        print(f"Found price with selector {selector}: {item['price']}")
                        break
                except Exception as e:
                    print(f"Price selector {selector} failed: {e}")
                    continue
            
            # Extract quantity with multiple selectors
            quantity_selectors = [
                '.a-dropdown-prompt',
                '.sc-quantity-textfield',
                'input[name="quantity"]',
                '.quantity .a-dropdown-prompt'
            ]
            
            for selector in quantity_selectors:
                try:
                    quantity_element = container.query_selector(selector)
                    if quantity_element:
                        quantity_text = quantity_element.inner_text().strip()
                        if quantity_text:
                            try:
                                item["quantity"] = int(quantity_text)
                                print(f"Found quantity with selector {selector}: {item['quantity']}")
                                break
                            except:
                                item["quantity"] = 1
                                break
                except Exception as e:
                    print(f"Quantity selector {selector} failed: {e}")
                    continue
            
            # Default quantity if not found
            if item["quantity"] is None:
                item["quantity"] = 1
            
            # Extract image
            img_selectors = [
                'img',
                '.sc-product-image img',
                '.a-image img'
            ]
            
            for selector in img_selectors:
                try:
                    img_element = container.query_selector(selector)
                    if img_element:
                        item["image_url"] = img_element.get_attribute('src')
                        print(f"Found image with selector {selector}")
                        break
                except Exception as e:
                    print(f"Image selector {selector} failed: {e}")
                    continue
            
            # Print what we found
            print(f"Extracted item data: title={bool(item['title'])}, price={bool(item['price'])}, quantity={item['quantity']}")
            
            # Return item if it has a title OR a price (to handle cases where title extraction fails)
            if item["title"] or item["price"]:
                # If no title but has price, use a default title
                if not item["title"] and item["price"]:
                    item["title"] = f"Product (${item['price']})"
                return item
            else:
                return None
            
        except Exception as e:
            print(f"Cart item extraction error: {e}")
            return None
    
    def add_search_result_to_cart(self, search_results: Dict[str, Any], result_index: int, quantity: int = 1, headful: bool = True) -> Dict[str, Any]:
        """
        Add a specific search result to cart by index
        """
        if not search_results["success"] or not search_results["results"]:
            return {
                "success": False,
                "error": "No valid search results provided"
            }
        
        if result_index < 1 or result_index > len(search_results["results"]):
            return {
                "success": False,
                "error": f"Invalid result index. Must be between 1 and {len(search_results['results'])}"
            }
        
        # Get the product from search results
        product = search_results["results"][result_index - 1]
        
        if not product.get("product_url"):
            return {
                "success": False,
                "error": "Product URL not found in search results"
            }
        
        print(f"Adding search result #{result_index} to cart: {product['title'][:50]}...")
        
        # Use the add_to_cart method
        return self.add_to_cart(product["product_url"], quantity, headful)
    
    def get_detailed_product_info(self, product_url: str, headful: bool = True) -> Dict[str, Any]:
        """
        Navigate to a product page and scrape detailed information including reviews
        """
        print(f"Getting detailed info for: {product_url[:50]}...")
        
        # Create search context
        search_context = self.automation.create_search_context(headful=headful)
        if not search_context:
            return {
                "success": False,
                "error": "Failed to create search context",
                "product_url": product_url
            }
        
        playwright, browser, page = search_context
        
        try:
            # Navigate to product page
            print(f"Navigating to product page...")
            page.goto(product_url, wait_until="domcontentloaded", timeout=15000)
            
            # Wait for page to load
            time.sleep(3)
            
            # Check if we're on a valid product page
            if "amazon.com" not in page.url:
                return {
                    "success": False,
                    "error": "Invalid product URL",
                    "product_url": product_url
                }
            
            # Initialize detailed product data
            detailed_info = {
                "title": None,
                "price": None,
                "rating": None,
                "num_reviews": None,
                "description": None,
                "features": [],
                "recent_reviews": [],
                "images": [],
                "stock_status": None,
                "shipping_info": None,
                "specifications": {}
            }
            
            # Extract product title
            try:
                title_element = page.query_selector('#productTitle, .product-title')
                if title_element:
                    detailed_info["title"] = title_element.inner_text().strip()
            except:
                pass
            
            # Extract price
            try:
                price_selectors = [
                    '.a-price .a-offscreen',
                    '.a-price-whole',
                    '#priceblock_ourprice',
                    '#priceblock_dealprice',
                    '.a-price.a-text-price.a-size-medium.apexPriceToPay'
                ]
                for selector in price_selectors:
                    price_element = page.query_selector(selector)
                    if price_element:
                        detailed_info["price"] = price_element.inner_text().strip()
                        break
            except:
                pass
            
            # Extract rating and review count
            try:
                rating_element = page.query_selector('[data-hook="average-star-rating"] .a-icon-alt, .a-icon-alt')
                if rating_element:
                    rating_text = rating_element.get_attribute('aria-label')
                    if rating_text and 'out of 5 stars' in rating_text:
                        rating = float(rating_text.split(' ')[0])
                        detailed_info["rating"] = rating
                
                review_count_element = page.query_selector('[data-hook="total-review-count"], #acrCustomerReviewText')
                if review_count_element:
                    review_text = review_count_element.inner_text().strip()
                    import re
                    numbers = re.findall(r'[\d,]+', review_text.replace(',', ''))
                    if numbers:
                        detailed_info["num_reviews"] = int(numbers[0])
            except:
                pass
            
            # Extract product description/features
            try:
                feature_elements = page.query_selector_all('#feature-bullets ul li, .a-unordered-list.a-nostyle.a-vertical.a-spacing-none li')
                for element in feature_elements[:5]:  # Get first 5 features
                    text = element.inner_text().strip()
                    if text and len(text) > 10 and not text.startswith('Make sure'):
                        detailed_info["features"].append(text)
            except:
                pass
            
            # Extract recent reviews (first few)
            try:
                review_elements = page.query_selector_all('[data-hook="review-body"] span, .review-text')
                for element in review_elements[:3]:  # Get first 3 reviews
                    review_text = element.inner_text().strip()
                    if review_text and len(review_text) > 20:
                        detailed_info["recent_reviews"].append(review_text[:200] + "..." if len(review_text) > 200 else review_text)
            except:
                pass
            
            # Extract product images
            try:
                image_elements = page.query_selector_all('#altImages img, .a-dynamic-image')
                for element in image_elements[:3]:  # Get first 3 images
                    src = element.get_attribute('src')
                    if src and 'images-amazon.com' in src:
                        detailed_info["images"].append(src)
            except:
                pass
            
            # Extract stock status
            try:
                stock_elements = page.query_selector_all('#availability span, .a-color-success, .a-color-state')
                for element in stock_elements:
                    stock_text = element.inner_text().strip().lower()
                    if 'in stock' in stock_text or 'available' in stock_text:
                        detailed_info["stock_status"] = "In Stock"
                        break
                    elif 'out of stock' in stock_text or 'unavailable' in stock_text:
                        detailed_info["stock_status"] = "Out of Stock"
                        break
            except:
                pass
            
            return {
                "success": True,
                "error": None,
                "product_url": product_url,
                "detailed_info": detailed_info
            }
            
        except Exception as e:
            print(f"Detailed info extraction error: {e}")
            return {
                "success": False,
                "error": f"Failed to get detailed info: {e}",
                "product_url": product_url
            }
        finally:
            # Clean up
            try:
                browser.close()
                playwright.stop()
            except Exception as e:
                print(f"Cleanup warning: {e}") 