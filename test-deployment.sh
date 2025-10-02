#!/bin/bash

# Test script for OpenShift deployment

APP_URL="${1:-http://localhost:8080}"

echo "🧪 Testing Time Simulation System"
echo "Testing URL: $APP_URL"
echo "================================"

# Test health endpoint
echo "1️⃣  Testing health endpoint..."
if curl -s -f "$APP_URL/health" > /dev/null; then
    echo "   ✅ Health check: PASS"
    curl -s "$APP_URL/health" | python -m json.tool
else
    echo "   ❌ Health check: FAIL"
fi

echo ""

# Test readiness endpoint  
echo "2️⃣  Testing readiness endpoint..."
if curl -s -f "$APP_URL/ready" > /dev/null; then
    echo "   ✅ Readiness check: PASS"
    curl -s "$APP_URL/ready" | python -m json.tool
else
    echo "   ❌ Readiness check: FAIL"
fi

echo ""

# Test main page
echo "3️⃣  Testing main application..."
if curl -s -f "$APP_URL/" > /dev/null; then
    echo "   ✅ Main page: PASS"
else
    echo "   ❌ Main page: FAIL"
fi

echo ""

# Test API endpoint
echo "4️⃣  Testing API endpoint..."
TEST_DATE=$(date +%Y-%m-%d)
if curl -s -f "$APP_URL/api/analysis/$TEST_DATE" > /dev/null; then
    echo "   ✅ API endpoint: PASS"
else
    echo "   ❌ API endpoint: FAIL (expected for new installation)"
fi

echo ""
echo "🎯 Test Summary Complete"
echo "If all tests pass, your application is ready for production use!"