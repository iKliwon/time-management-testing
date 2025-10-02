#!/bin/bash

# Quick OpenShift Deployment Script for Time Simulation System

set -e

PROJECT_NAME="time-simulation"
APP_NAME="time-simulation-app"

echo "🚀 OpenShift Deployment Script for Time Simulation System"
echo "================================================"

# Check if oc is installed
if ! command -v oc &> /dev/null; then
    echo "❌ OpenShift CLI (oc) is not installed or not in PATH"
    echo "Please install oc CLI: https://docs.openshift.com/container-platform/4.12/cli_reference/openshift_cli/getting-started-cli.html"
    exit 1
fi

# Check if logged in to OpenShift
if ! oc whoami &> /dev/null; then
    echo "❌ Not logged in to OpenShift cluster"
    echo "Please login: oc login https://your-cluster-url"
    exit 1
fi

echo "✅ OpenShift CLI found and authenticated"
echo "Current user: $(oc whoami)"
echo "Current cluster: $(oc whoami --show-server)"

# Create or switch to project
echo "📁 Creating/switching to project: $PROJECT_NAME"
oc new-project $PROJECT_NAME 2>/dev/null || oc project $PROJECT_NAME

# Apply configurations
echo "⚙️  Applying configurations..."
oc apply -f openshift-config.yaml
echo "✅ ConfigMap and Secret created"

oc apply -f openshift-deployment.yaml
echo "✅ Deployment, Service, Route, and PVC created"

# Wait for deployment
echo "⏳ Waiting for deployment to be ready..."
oc wait --for=condition=available --timeout=300s deployment/$APP_NAME

# Get route URL
ROUTE_URL=$(oc get route time-simulation-route -o jsonpath='{.spec.host}')

echo ""
echo "🎉 Deployment completed successfully!"
echo "================================================"
echo "📊 Application Status:"
oc get pods -l app=time-simulation
echo ""
echo "🌐 Application URL: https://$ROUTE_URL"
echo ""
echo "📋 Useful Commands:"
echo "  View logs:    oc logs -f deployment/$APP_NAME"
echo "  Check status: oc get pods -l app=time-simulation"
echo "  Debug shell:  oc rsh deployment/$APP_NAME"
echo "  Health check: curl -k https://$ROUTE_URL/health"
echo ""
echo "🔧 To update the application:"
echo "  oc rollout restart deployment/$APP_NAME"
echo ""
echo "🗑️  To remove everything:"
echo "  oc delete project $PROJECT_NAME"