#!/usr/bin/env python3
"""
Backend API Testing for Athletics Club
Tests all authentication endpoints systematically
"""

import requests
import json
import sys
from datetime import datetime

# Use the production backend URL from frontend/.env
BASE_URL = "https://70e2663e-f794-431d-8526-f5a1c025b8d6.preview.emergentagent.com/api"

class BackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.test_results = []
        
    def log_test(self, test_name, success, message, details=None):
        """Log test results"""
        result = {
            'test': test_name,
            'success': success,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'details': details or {}
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name} - {message}")
        if details and not success:
            print(f"   Details: {details}")
    
    def test_registration_api(self):
        """Test Member Registration API (POST /api/register)"""
        print("\n=== Testing Registration API ===")
        
        # Test 1: Successful registration with valid data
        test_user = {
            "username": "sarah_runner",
            "email": "sarah.johnson@email.com",
            "password": "SecurePass123!",
            "full_name": "Sarah Johnson"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/register", json=test_user)
            if response.status_code == 200:
                data = response.json()
                if "member_id" in data and "message" in data:
                    self.log_test("Registration - Valid Data", True, "User registered successfully", 
                                {"member_id": data.get("member_id"), "response": data})
                    self.test_user = test_user  # Store for later tests
                else:
                    self.log_test("Registration - Valid Data", False, "Invalid response format", 
                                {"response": data})
            else:
                self.log_test("Registration - Valid Data", False, f"HTTP {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Registration - Valid Data", False, f"Request failed: {str(e)}")
            return False
        
        # Test 2: Duplicate username validation
        duplicate_user = {
            "username": "sarah_runner",  # Same username
            "email": "different@email.com",
            "password": "AnotherPass123!",
            "full_name": "Different Person"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/register", json=duplicate_user)
            if response.status_code == 400:
                data = response.json()
                if "Username already taken" in data.get("detail", ""):
                    self.log_test("Registration - Duplicate Username", True, "Correctly rejected duplicate username")
                else:
                    self.log_test("Registration - Duplicate Username", False, "Wrong error message", 
                                {"response": data})
            else:
                self.log_test("Registration - Duplicate Username", False, f"Expected 400, got {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Registration - Duplicate Username", False, f"Request failed: {str(e)}")
        
        # Test 3: Duplicate email validation
        duplicate_email = {
            "username": "different_user",
            "email": "sarah.johnson@email.com",  # Same email
            "password": "AnotherPass123!",
            "full_name": "Different Person"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/register", json=duplicate_email)
            if response.status_code == 400:
                data = response.json()
                if "Email already registered" in data.get("detail", ""):
                    self.log_test("Registration - Duplicate Email", True, "Correctly rejected duplicate email")
                else:
                    self.log_test("Registration - Duplicate Email", False, "Wrong error message", 
                                {"response": data})
            else:
                self.log_test("Registration - Duplicate Email", False, f"Expected 400, got {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Registration - Duplicate Email", False, f"Request failed: {str(e)}")
        
        return True
    
    def test_login_api(self):
        """Test Member Login API (POST /api/login)"""
        print("\n=== Testing Login API ===")
        
        if not hasattr(self, 'test_user'):
            self.log_test("Login - Setup", False, "No test user available from registration")
            return False
        
        # Test 1: Successful login with valid credentials
        login_data = {
            "username": self.test_user["username"],
            "password": self.test_user["password"]
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/login", json=login_data)
            if response.status_code == 200:
                data = response.json()
                if "user" in data and "message" in data:
                    user_data = data["user"]
                    expected_fields = ["id", "username", "email", "full_name", "registration_date"]
                    if all(field in user_data for field in expected_fields):
                        self.log_test("Login - Valid Credentials", True, "Login successful with complete user data", 
                                    {"user": user_data})
                        self.logged_in = True
                    else:
                        self.log_test("Login - Valid Credentials", False, "Incomplete user data in response", 
                                    {"user": user_data, "missing_fields": [f for f in expected_fields if f not in user_data]})
                else:
                    self.log_test("Login - Valid Credentials", False, "Invalid response format", 
                                {"response": data})
            else:
                self.log_test("Login - Valid Credentials", False, f"HTTP {response.status_code}", 
                            {"response": response.text})
                return False
        except Exception as e:
            self.log_test("Login - Valid Credentials", False, f"Request failed: {str(e)}")
            return False
        
        # Test 2: Login failure with invalid username
        invalid_login = {
            "username": "nonexistent_user",
            "password": self.test_user["password"]
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/login", json=invalid_login)
            if response.status_code == 401:
                self.log_test("Login - Invalid Username", True, "Correctly rejected invalid username")
            else:
                self.log_test("Login - Invalid Username", False, f"Expected 401, got {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Login - Invalid Username", False, f"Request failed: {str(e)}")
        
        # Test 3: Login failure with invalid password
        invalid_password = {
            "username": self.test_user["username"],
            "password": "WrongPassword123!"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/login", json=invalid_password)
            if response.status_code == 401:
                self.log_test("Login - Invalid Password", True, "Correctly rejected invalid password")
            else:
                self.log_test("Login - Invalid Password", False, f"Expected 401, got {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Login - Invalid Password", False, f"Request failed: {str(e)}")
        
        return True
    
    def test_auth_status_api(self):
        """Test Auth Status Check API (GET /api/auth-status)"""
        print("\n=== Testing Auth Status API ===")
        
        # Test 1: Auth status when logged in
        if hasattr(self, 'logged_in') and self.logged_in:
            try:
                response = self.session.get(f"{BASE_URL}/auth-status")
                if response.status_code == 200:
                    data = response.json()
                    if data.get("authenticated") == True and "user" in data:
                        user_data = data["user"]
                        expected_fields = ["id", "username", "email", "full_name", "registration_date"]
                        if all(field in user_data for field in expected_fields):
                            self.log_test("Auth Status - Logged In", True, "Correctly shows authenticated status with user data", 
                                        {"response": data})
                        else:
                            self.log_test("Auth Status - Logged In", False, "Incomplete user data", 
                                        {"user": user_data})
                    else:
                        self.log_test("Auth Status - Logged In", False, "Invalid response format", 
                                    {"response": data})
                else:
                    self.log_test("Auth Status - Logged In", False, f"HTTP {response.status_code}", 
                                {"response": response.text})
            except Exception as e:
                self.log_test("Auth Status - Logged In", False, f"Request failed: {str(e)}")
        
        # Test 2: Auth status when not logged in (will test after logout)
        return True
    
    def test_profile_api(self):
        """Test Protected Profile API (GET /api/profile)"""
        print("\n=== Testing Profile API ===")
        
        # Test 1: Access profile when authenticated
        if hasattr(self, 'logged_in') and self.logged_in:
            try:
                response = self.session.get(f"{BASE_URL}/profile")
                if response.status_code == 200:
                    data = response.json()
                    expected_fields = ["id", "username", "email", "full_name", "registration_date"]
                    if all(field in data for field in expected_fields):
                        self.log_test("Profile - Authenticated Access", True, "Successfully retrieved profile data", 
                                    {"profile": data})
                    else:
                        self.log_test("Profile - Authenticated Access", False, "Incomplete profile data", 
                                    {"profile": data, "missing_fields": [f for f in expected_fields if f not in data]})
                else:
                    self.log_test("Profile - Authenticated Access", False, f"HTTP {response.status_code}", 
                                {"response": response.text})
            except Exception as e:
                self.log_test("Profile - Authenticated Access", False, f"Request failed: {str(e)}")
        
        return True
    
    def test_logout_api(self):
        """Test Logout API (POST /api/logout)"""
        print("\n=== Testing Logout API ===")
        
        # Test 1: Logout functionality
        try:
            response = self.session.post(f"{BASE_URL}/logout")
            if response.status_code == 200:
                data = response.json()
                if "message" in data:
                    self.log_test("Logout - Clear Session", True, "Logout successful", 
                                {"response": data})
                    self.logged_in = False
                else:
                    self.log_test("Logout - Clear Session", False, "Invalid response format", 
                                {"response": data})
            else:
                self.log_test("Logout - Clear Session", False, f"HTTP {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Logout - Clear Session", False, f"Request failed: {str(e)}")
        
        # Test 2: Verify session is cleared - check auth status
        try:
            response = self.session.get(f"{BASE_URL}/auth-status")
            if response.status_code == 200:
                data = response.json()
                if data.get("authenticated") == False and data.get("user") is None:
                    self.log_test("Auth Status - After Logout", True, "Correctly shows unauthenticated status", 
                                {"response": data})
                else:
                    self.log_test("Auth Status - After Logout", False, "Session not properly cleared", 
                                {"response": data})
            else:
                self.log_test("Auth Status - After Logout", False, f"HTTP {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Auth Status - After Logout", False, f"Request failed: {str(e)}")
        
        # Test 3: Verify protected endpoints return 401 after logout
        try:
            response = self.session.get(f"{BASE_URL}/profile")
            if response.status_code == 401:
                self.log_test("Profile - After Logout", True, "Correctly returns 401 for protected endpoint")
            else:
                self.log_test("Profile - After Logout", False, f"Expected 401, got {response.status_code}", 
                            {"response": response.text})
        except Exception as e:
            self.log_test("Profile - After Logout", False, f"Request failed: {str(e)}")
        
        return True
    
    def run_all_tests(self):
        """Run all backend API tests in sequence"""
        print(f"🚀 Starting Backend API Tests")
        print(f"📍 Testing against: {BASE_URL}")
        print("=" * 60)
        
        # Test sequence
        tests = [
            self.test_registration_api,
            self.test_login_api,
            self.test_auth_status_api,
            self.test_profile_api,
            self.test_logout_api
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                print(f"❌ Test suite error: {str(e)}")
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n🔍 FAILED TESTS:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  • {result['test']}: {result['message']}")
        
        return failed_tests == 0

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)