#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Ecommerce Application
Tests all endpoints: Products, Authentication, Cart, and Orders
"""

import requests
import json
import sys
from typing import Dict, Any, Optional

# Base URL from frontend environment
BASE_URL = "https://reactshop-woo.preview.emergentagent.com/api"

class EcommerceAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.auth_token = None
        self.user_data = None
        self.cart_items = []
        self.order_id = None
        self.test_results = {
            "products": {},
            "auth": {},
            "cart": {},
            "orders": {}
        }
        
    def log_test(self, category: str, test_name: str, success: bool, details: str = ""):
        """Log test results"""
        self.test_results[category][test_name] = {
            "success": success,
            "details": details
        }
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {category.upper()}: {test_name}")
        if details:
            print(f"    Details: {details}")
        print()

    def make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, 
                    headers: Optional[Dict] = None) -> requests.Response:
        """Make HTTP request with proper error handling"""
        url = f"{self.base_url}{endpoint}"
        default_headers = {"Content-Type": "application/json"}
        
        if headers:
            default_headers.update(headers)
            
        if self.auth_token and "Authorization" not in default_headers:
            default_headers["Authorization"] = f"Bearer {self.auth_token}"
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=default_headers, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, json=data, headers=default_headers, timeout=30)
            elif method.upper() == "PUT":
                response = requests.put(url, json=data, headers=default_headers, timeout=30)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=default_headers, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
                
            return response
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}")
            raise

    def test_products_api(self):
        """Test Products API endpoints"""
        print("=" * 50)
        print("TESTING PRODUCTS API")
        print("=" * 50)
        
        # Test 1: Get all products
        try:
            response = self.make_request("GET", "/products")
            if response.status_code == 200:
                data = response.json()
                products_count = len(data.get("products", []))
                expected_count = 20
                if products_count == expected_count:
                    self.log_test("products", "get_all_products", True, 
                                f"Retrieved {products_count} products as expected")
                else:
                    self.log_test("products", "get_all_products", False, 
                                f"Expected {expected_count} products, got {products_count}")
            else:
                self.log_test("products", "get_all_products", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("products", "get_all_products", False, f"Exception: {str(e)}")

        # Test 2: Search for iPhone products
        try:
            response = self.make_request("GET", "/products?search=iPhone")
            if response.status_code == 200:
                data = response.json()
                products = data.get("products", [])
                iphone_found = any("iPhone" in product.get("name", "") for product in products)
                if iphone_found:
                    self.log_test("products", "search_iphone", True, 
                                f"Found iPhone products in search results")
                else:
                    self.log_test("products", "search_iphone", False, 
                                "No iPhone products found in search results")
            else:
                self.log_test("products", "search_iphone", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("products", "search_iphone", False, f"Exception: {str(e)}")

        # Test 3: Get specific product (prod-1)
        try:
            response = self.make_request("GET", "/products/prod-1")
            if response.status_code == 200:
                product = response.json()
                if product.get("id") == "prod-1":
                    self.log_test("products", "get_product_by_id", True, 
                                f"Retrieved product: {product.get('name')}")
                else:
                    self.log_test("products", "get_product_by_id", False, 
                                "Product ID mismatch")
            else:
                self.log_test("products", "get_product_by_id", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("products", "get_product_by_id", False, f"Exception: {str(e)}")

        # Test 4: Get all categories
        try:
            response = self.make_request("GET", "/categories")
            if response.status_code == 200:
                categories = response.json()
                expected_count = 4
                if len(categories) == expected_count:
                    self.log_test("products", "get_categories", True, 
                                f"Retrieved {len(categories)} categories as expected")
                else:
                    self.log_test("products", "get_categories", False, 
                                f"Expected {expected_count} categories, got {len(categories)}")
            else:
                self.log_test("products", "get_categories", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("products", "get_categories", False, f"Exception: {str(e)}")

    def test_auth_api(self):
        """Test Authentication API endpoints"""
        print("=" * 50)
        print("TESTING AUTHENTICATION API")
        print("=" * 50)
        
        # Test 1: Register new user
        user_data = {
            "email": "shopper@test.com",
            "username": "shopper",
            "password": "test123456"
        }
        
        try:
            response = self.make_request("POST", "/auth/register", data=user_data)
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.auth_token = data["access_token"]
                    self.user_data = data["user"]
                    self.log_test("auth", "register_user", True, 
                                f"User registered: {self.user_data.get('username')}")
                else:
                    self.log_test("auth", "register_user", False, 
                                "Missing access_token or user in response")
            else:
                # User might already exist, try login instead
                if response.status_code == 400 and "already registered" in response.text:
                    self.log_test("auth", "register_user", True, 
                                "User already exists (expected for repeated tests)")
                else:
                    self.log_test("auth", "register_user", False, 
                                f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("auth", "register_user", False, f"Exception: {str(e)}")

        # Test 2: Login user
        login_data = {
            "email": "shopper@test.com",
            "password": "test123456"
        }
        
        try:
            response = self.make_request("POST", "/auth/login", data=login_data)
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.auth_token = data["access_token"]
                    self.user_data = data["user"]
                    self.log_test("auth", "login_user", True, 
                                f"User logged in: {self.user_data.get('username')}")
                else:
                    self.log_test("auth", "login_user", False, 
                                "Missing access_token or user in response")
            else:
                self.log_test("auth", "login_user", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("auth", "login_user", False, f"Exception: {str(e)}")

        # Test 3: Get current user info
        if self.auth_token:
            try:
                response = self.make_request("GET", "/auth/me")
                if response.status_code == 200:
                    user_info = response.json()
                    if user_info.get("email") == "shopper@test.com":
                        self.log_test("auth", "get_current_user", True, 
                                    f"Retrieved user info: {user_info.get('username')}")
                    else:
                        self.log_test("auth", "get_current_user", False, 
                                    "User info mismatch")
                else:
                    self.log_test("auth", "get_current_user", False, 
                                f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test("auth", "get_current_user", False, f"Exception: {str(e)}")
        else:
            self.log_test("auth", "get_current_user", False, "No auth token available")

    def test_cart_api(self):
        """Test Cart API endpoints"""
        print("=" * 50)
        print("TESTING CART API")
        print("=" * 50)
        
        if not self.auth_token:
            self.log_test("cart", "all_tests", False, "No auth token available")
            return

        # Test 1: Add product to cart (prod-1, quantity: 2)
        try:
            cart_data = {
                "product_id": "prod-1",
                "quantity": 2
            }
            response = self.make_request("POST", "/cart/add", data=cart_data)
            if response.status_code == 200:
                data = response.json()
                self.log_test("cart", "add_product_to_cart", True, 
                            f"Added product to cart: {data.get('message')}")
            else:
                self.log_test("cart", "add_product_to_cart", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("cart", "add_product_to_cart", False, f"Exception: {str(e)}")

        # Test 2: Get cart items
        try:
            response = self.make_request("GET", "/cart")
            if response.status_code == 200:
                data = response.json()
                self.cart_items = data.get("items", [])
                if len(self.cart_items) > 0:
                    self.log_test("cart", "get_cart_items", True, 
                                f"Retrieved {len(self.cart_items)} cart items")
                else:
                    self.log_test("cart", "get_cart_items", False, 
                                "No items found in cart")
            else:
                self.log_test("cart", "get_cart_items", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("cart", "get_cart_items", False, f"Exception: {str(e)}")

        # Test 3: Update cart item quantity to 3
        if self.cart_items:
            try:
                item_id = self.cart_items[0]["id"]
                update_data = {"quantity": 3}
                response = self.make_request("PUT", f"/cart/update/{item_id}", data=update_data)
                if response.status_code == 200:
                    self.log_test("cart", "update_cart_item", True, 
                                "Cart item quantity updated to 3")
                else:
                    self.log_test("cart", "update_cart_item", False, 
                                f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test("cart", "update_cart_item", False, f"Exception: {str(e)}")
        else:
            self.log_test("cart", "update_cart_item", False, "No cart items to update")

        # Test 4: Add another product (prod-6)
        try:
            cart_data = {
                "product_id": "prod-6",
                "quantity": 1
            }
            response = self.make_request("POST", "/cart/add", data=cart_data)
            if response.status_code == 200:
                self.log_test("cart", "add_second_product", True, 
                            "Added second product to cart")
            else:
                self.log_test("cart", "add_second_product", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("cart", "add_second_product", False, f"Exception: {str(e)}")

        # Test 5: Verify cart has 2 items
        try:
            response = self.make_request("GET", "/cart")
            if response.status_code == 200:
                data = response.json()
                items = data.get("items", [])
                if len(items) == 2:
                    self.log_test("cart", "verify_two_items", True, 
                                f"Cart has {len(items)} items as expected")
                    self.cart_items = items  # Update cart items
                else:
                    self.log_test("cart", "verify_two_items", False, 
                                f"Expected 2 items, found {len(items)}")
            else:
                self.log_test("cart", "verify_two_items", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("cart", "verify_two_items", False, f"Exception: {str(e)}")

        # Test 6: Remove first item from cart
        if self.cart_items:
            try:
                item_id = self.cart_items[0]["id"]
                response = self.make_request("DELETE", f"/cart/remove/{item_id}")
                if response.status_code == 200:
                    self.log_test("cart", "remove_cart_item", True, 
                                "Removed first item from cart")
                else:
                    self.log_test("cart", "remove_cart_item", False, 
                                f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test("cart", "remove_cart_item", False, f"Exception: {str(e)}")
        else:
            self.log_test("cart", "remove_cart_item", False, "No cart items to remove")

    def test_orders_api(self):
        """Test Orders API endpoints"""
        print("=" * 50)
        print("TESTING ORDERS API")
        print("=" * 50)
        
        if not self.auth_token:
            self.log_test("orders", "all_tests", False, "No auth token available")
            return

        # First, get current cart items for order creation
        try:
            response = self.make_request("GET", "/cart")
            if response.status_code == 200:
                cart_data = response.json()
                cart_items = cart_data.get("items", [])
                cart_total = cart_data.get("total", 0)
            else:
                cart_items = []
                cart_total = 0
        except:
            cart_items = []
            cart_total = 0

        # Test 1: Create order with cart items
        if cart_items:
            try:
                order_data = {
                    "items": [
                        {
                            "product_id": item["product_id"],
                            "product_name": item["product_name"],
                            "product_price": item["product_price"],
                            "quantity": item["quantity"]
                        } for item in cart_items
                    ],
                    "total": cart_total,
                    "payment_method": "paypal",
                    "shipping_address": {
                        "street": "123 Test Street",
                        "city": "Test City",
                        "state": "Test State",
                        "zip": "12345"
                    }
                }
                response = self.make_request("POST", "/orders", data=order_data)
                if response.status_code == 200:
                    order = response.json()
                    self.order_id = order.get("id")
                    self.log_test("orders", "create_order", True, 
                                f"Order created: {order.get('order_number')}")
                else:
                    self.log_test("orders", "create_order", False, 
                                f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test("orders", "create_order", False, f"Exception: {str(e)}")
        else:
            # Create a test order with sample data
            try:
                order_data = {
                    "items": [
                        {
                            "product_id": "prod-1",
                            "product_name": "iPhone 15 Pro",
                            "product_price": 999.99,
                            "quantity": 1
                        }
                    ],
                    "total": 999.99,
                    "payment_method": "paypal"
                }
                response = self.make_request("POST", "/orders", data=order_data)
                if response.status_code == 200:
                    order = response.json()
                    self.order_id = order.get("id")
                    self.log_test("orders", "create_order", True, 
                                f"Order created: {order.get('order_number')}")
                else:
                    self.log_test("orders", "create_order", False, 
                                f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test("orders", "create_order", False, f"Exception: {str(e)}")

        # Test 2: Get user orders
        try:
            response = self.make_request("GET", "/orders")
            if response.status_code == 200:
                orders = response.json()
                if len(orders) > 0:
                    self.log_test("orders", "get_user_orders", True, 
                                f"Retrieved {len(orders)} orders")
                else:
                    self.log_test("orders", "get_user_orders", True, 
                                "No orders found (valid for new user)")
            else:
                self.log_test("orders", "get_user_orders", False, 
                            f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("orders", "get_user_orders", False, f"Exception: {str(e)}")

        # Test 3: Get specific order details
        if self.order_id:
            try:
                response = self.make_request("GET", f"/orders/{self.order_id}")
                if response.status_code == 200:
                    order = response.json()
                    if order.get("id") == self.order_id:
                        self.log_test("orders", "get_order_details", True, 
                                    f"Retrieved order details: {order.get('order_number')}")
                    else:
                        self.log_test("orders", "get_order_details", False, 
                                    "Order ID mismatch")
                else:
                    self.log_test("orders", "get_order_details", False, 
                                f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test("orders", "get_order_details", False, f"Exception: {str(e)}")
        else:
            self.log_test("orders", "get_order_details", False, "No order ID available")

    def run_all_tests(self):
        """Run all API tests"""
        print(f"Starting comprehensive API testing for: {self.base_url}")
        print("=" * 80)
        
        # Test in order: Products -> Auth -> Cart -> Orders
        self.test_products_api()
        self.test_auth_api()
        self.test_cart_api()
        self.test_orders_api()
        
        # Print summary
        self.print_summary()

    def print_summary(self):
        """Print test results summary"""
        print("=" * 80)
        print("TEST RESULTS SUMMARY")
        print("=" * 80)
        
        total_tests = 0
        passed_tests = 0
        
        for category, tests in self.test_results.items():
            if tests:
                print(f"\n{category.upper()} API:")
                for test_name, result in tests.items():
                    total_tests += 1
                    status = "✅ PASS" if result["success"] else "❌ FAIL"
                    print(f"  {status} {test_name}")
                    if result["success"]:
                        passed_tests += 1
                    elif result["details"]:
                        print(f"    Error: {result['details']}")
        
        print(f"\n{'='*80}")
        print(f"OVERALL RESULTS: {passed_tests}/{total_tests} tests passed")
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        print(f"SUCCESS RATE: {success_rate:.1f}%")
        
        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED!")
        else:
            print(f"⚠️  {total_tests - passed_tests} tests failed")
        
        return passed_tests == total_tests

if __name__ == "__main__":
    tester = EcommerceAPITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)