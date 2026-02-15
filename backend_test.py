#!/usr/bin/env python3
"""
Restaurant Management API Backend Test Suite
Tests all API endpoints for the Restaurant Management System
"""

import requests
import json
import sys
from decimal import Decimal

# Use the frontend EXPO_PUBLIC_BACKEND_URL from frontend/.env
BACKEND_URL = "https://dine-quick-pro.preview.emergentagent.com"
API_BASE_URL = f"{BACKEND_URL}/api"

# Test data
VALID_ORDER_DATA = {
    "customer_name": "Alice Johnson",
    "phone": "+1-555-0123",
    "address": "123 Main Street, New York, NY 10001",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 4, "quantity": 1}
    ]
}

INVALID_ORDER_DATA_EMPTY_ITEMS = {
    "customer_name": "Bob Smith",
    "phone": "+1-555-0456",
    "address": "456 Oak Avenue, Los Angeles, CA 90210",
    "items": []
}

INVALID_ORDER_DATA_NONEXISTENT_PRODUCT = {
    "customer_name": "Charlie Brown",
    "phone": "+1-555-0789",
    "address": "789 Pine Road, Chicago, IL 60601",
    "items": [
        {"product_id": 9999, "quantity": 1}
    ]
}

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
    
    def add_success(self, test_name):
        self.passed += 1
        print(f"✅ {test_name}")
    
    def add_failure(self, test_name, error):
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
        print(f"❌ {test_name}: {error}")
    
    def summary(self):
        total = self.passed + self.failed
        print(f"\n=== TEST SUMMARY ===")
        print(f"Total Tests: {total}")
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        if self.errors:
            print(f"\nErrors:")
            for error in self.errors:
                print(f"  - {error}")
        return self.failed == 0

def test_api_root():
    """Test GET /api/ - API root endpoint"""
    try:
        response = requests.get(f"{API_BASE_URL}/", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data and "version" in data:
                results.add_success("API Root - Returns welcome message and version")
                return True
            else:
                results.add_failure("API Root", "Response missing required fields (message, version)")
                return False
        else:
            results.add_failure("API Root", f"HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        results.add_failure("API Root", f"Request failed: {str(e)}")
        return False

def test_get_menu():
    """Test GET /api/menu - Returns all categories with available products"""
    try:
        response = requests.get(f"{API_BASE_URL}/menu", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            # Validate response structure
            if "categories" not in data:
                results.add_failure("GET /api/menu", "Response missing 'categories' field")
                return False, None
            
            categories = data["categories"]
            if not isinstance(categories, list):
                results.add_failure("GET /api/menu", "'categories' should be a list")
                return False, None
            
            if len(categories) == 0:
                results.add_failure("GET /api/menu", "No categories returned")
                return False, None
            
            # Validate category structure
            for category in categories:
                required_cat_fields = ["id", "name", "slug", "products"]
                for field in required_cat_fields:
                    if field not in category:
                        results.add_failure("GET /api/menu", f"Category missing field '{field}'")
                        return False, None
                
                # Validate products structure
                if not isinstance(category["products"], list):
                    results.add_failure("GET /api/menu", "Category 'products' should be a list")
                    return False, None
                
                for product in category["products"]:
                    required_prod_fields = ["id", "name", "description", "price", "image_url", "calories", "is_available", "category_id"]
                    for field in required_prod_fields:
                        if field not in product:
                            results.add_failure("GET /api/menu", f"Product missing field '{field}'")
                            return False, None
            
            # Store first few product IDs for order testing
            all_products = []
            for cat in categories:
                all_products.extend(cat["products"])
            
            results.add_success("GET /api/menu - Returns correct structure with categories and products")
            return True, all_products[:5]  # Return first 5 products for testing
            
        else:
            results.add_failure("GET /api/menu", f"HTTP {response.status_code}: {response.text}")
            return False, None
            
    except requests.exceptions.RequestException as e:
        results.add_failure("GET /api/menu", f"Request failed: {str(e)}")
        return False, None

def test_create_order_valid(products):
    """Test POST /api/orders - Create order with valid data"""
    if not products or len(products) < 2:
        results.add_failure("POST /api/orders (valid)", "Not enough products available for testing")
        return False, None
    
    # Use actual product IDs from menu
    test_order = {
        "customer_name": "Alice Johnson",
        "phone": "+1-555-0123",
        "address": "123 Main Street, New York, NY 10001",
        "items": [
            {"product_id": products[0]["id"], "quantity": 2},
            {"product_id": products[1]["id"], "quantity": 1}
        ]
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/orders", 
            json=test_order,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 201:
            data = response.json()
            
            # Validate response structure
            required_fields = ["id", "customer_name", "phone", "address", "total_price", "status", "created_at", "items"]
            for field in required_fields:
                if field not in data:
                    results.add_failure("POST /api/orders (valid)", f"Response missing field '{field}'")
                    return False, None
            
            # Validate order details
            if data["customer_name"] != test_order["customer_name"]:
                results.add_failure("POST /api/orders (valid)", "Customer name mismatch")
                return False, None
            
            if len(data["items"]) != len(test_order["items"]):
                results.add_failure("POST /api/orders (valid)", "Items count mismatch")
                return False, None
            
            # Validate price calculation
            expected_total = (
                float(products[0]["price"]) * 2 + 
                float(products[1]["price"]) * 1
            )
            actual_total = float(data["total_price"])
            
            if abs(actual_total - expected_total) > 0.01:  # Allow small floating point differences
                results.add_failure("POST /api/orders (valid)", f"Price calculation incorrect. Expected: {expected_total}, Got: {actual_total}")
                return False, None
            
            results.add_success("POST /api/orders (valid) - Creates order with correct validation and price calculation")
            return True, data["id"]
            
        else:
            results.add_failure("POST /api/orders (valid)", f"HTTP {response.status_code}: {response.text}")
            return False, None
            
    except requests.exceptions.RequestException as e:
        results.add_failure("POST /api/orders (valid)", f"Request failed: {str(e)}")
        return False, None

def test_create_order_empty_items():
    """Test POST /api/orders - Create order with empty items (should fail)"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/orders", 
            json=INVALID_ORDER_DATA_EMPTY_ITEMS,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 422:  # Validation error expected
            results.add_success("POST /api/orders (empty items) - Correctly validates empty items array")
            return True
        elif response.status_code == 400:  # Also acceptable
            results.add_success("POST /api/orders (empty items) - Correctly validates empty items array")
            return True
        else:
            results.add_failure("POST /api/orders (empty items)", f"Expected 422/400, got HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        results.add_failure("POST /api/orders (empty items)", f"Request failed: {str(e)}")
        return False

def test_create_order_nonexistent_product():
    """Test POST /api/orders - Create order with non-existent product (should fail)"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/orders", 
            json=INVALID_ORDER_DATA_NONEXISTENT_PRODUCT,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 400:
            data = response.json()
            if "detail" in data and "not found" in data["detail"].lower():
                results.add_success("POST /api/orders (nonexistent product) - Correctly validates product existence")
                return True
            else:
                results.add_failure("POST /api/orders (nonexistent product)", f"Error message doesn't mention product not found: {data}")
                return False
        else:
            results.add_failure("POST /api/orders (nonexistent product)", f"Expected 400, got HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        results.add_failure("POST /api/orders (nonexistent product)", f"Request failed: {str(e)}")
        return False

def test_get_order_valid(order_id):
    """Test GET /api/orders/{id} - Get order status with valid ID"""
    if not order_id:
        results.add_failure("GET /api/orders/{id} (valid)", "No valid order ID available for testing")
        return False
    
    try:
        response = requests.get(f"{API_BASE_URL}/orders/{order_id}", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            # Validate response structure
            required_fields = ["id", "customer_name", "phone", "address", "total_price", "status", "created_at", "items"]
            for field in required_fields:
                if field not in data:
                    results.add_failure("GET /api/orders/{id} (valid)", f"Response missing field '{field}'")
                    return False
            
            # Validate order ID matches
            if data["id"] != order_id:
                results.add_failure("GET /api/orders/{id} (valid)", f"Order ID mismatch. Expected: {order_id}, Got: {data['id']}")
                return False
            
            # Validate items structure
            if not isinstance(data["items"], list):
                results.add_failure("GET /api/orders/{id} (valid)", "Items should be a list")
                return False
            
            for item in data["items"]:
                item_required_fields = ["id", "product_id", "quantity", "price_at_time"]
                for field in item_required_fields:
                    if field not in item:
                        results.add_failure("GET /api/orders/{id} (valid)", f"Order item missing field '{field}'")
                        return False
                
                # Check if product details are included
                if "product" in item and item["product"]:
                    product_fields = ["id", "name", "price"]
                    for field in product_fields:
                        if field not in item["product"]:
                            results.add_failure("GET /api/orders/{id} (valid)", f"Product details missing field '{field}'")
                            return False
            
            results.add_success("GET /api/orders/{id} (valid) - Returns order with correct structure and item details")
            return True
            
        else:
            results.add_failure("GET /api/orders/{id} (valid)", f"HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        results.add_failure("GET /api/orders/{id} (valid)", f"Request failed: {str(e)}")
        return False

def test_get_order_nonexistent():
    """Test GET /api/orders/{id} - Get order with non-existent ID (should return 404)"""
    try:
        response = requests.get(f"{API_BASE_URL}/orders/99999", timeout=10)
        
        if response.status_code == 404:
            data = response.json()
            if "detail" in data and "not found" in data["detail"].lower():
                results.add_success("GET /api/orders/{id} (nonexistent) - Correctly returns 404 for non-existent order")
                return True
            else:
                results.add_failure("GET /api/orders/{id} (nonexistent)", f"404 response doesn't mention order not found: {data}")
                return False
        else:
            results.add_failure("GET /api/orders/{id} (nonexistent)", f"Expected 404, got HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        results.add_failure("GET /api/orders/{id} (nonexistent)", f"Request failed: {str(e)}")
        return False

def main():
    """Run all tests"""
    global results
    results = TestResults()
    
    print(f"🧪 Testing Restaurant Management API at: {API_BASE_URL}")
    print("=" * 60)
    
    # Test API root
    test_api_root()
    
    # Test GET /api/menu
    menu_success, products = test_get_menu()
    
    # Test POST /api/orders with valid data
    order_success, order_id = False, None
    if menu_success and products:
        order_success, order_id = test_create_order_valid(products)
    
    # Test POST /api/orders with invalid data
    test_create_order_empty_items()
    test_create_order_nonexistent_product()
    
    # Test GET /api/orders/{id}
    if order_success and order_id:
        test_get_order_valid(order_id)
    
    # Test GET /api/orders/{id} with non-existent ID
    test_get_order_nonexistent()
    
    # Print final results
    success = results.summary()
    
    if success:
        print(f"\n🎉 All tests passed! Backend API is working correctly.")
        sys.exit(0)
    else:
        print(f"\n⚠️  {results.failed} test(s) failed. Backend needs attention.")
        sys.exit(1)

if __name__ == "__main__":
    main()