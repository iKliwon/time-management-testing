#!/bin/bash

# Build and Deploy from Source to OpenShift

set -e

PROJECT_NAME="time-simulation"
APP_NAME="time-simulation"

echo "🔨 Building and Deploying Time Simulation System from Source"
echo "========================================================"

# Create project if it doesn't exist
oc new-project $PROJECT_NAME 2>/dev/null || oc project $PROJECT_NAME

# Create build configuration if it doesn't exist
if ! oc get bc/$APP_NAME &> /dev/null; then
    echo "📦 Creating build configuration..."
    oc new-build --binary --name=$APP_NAME --strategy=docker
fi

# Start build from current directory
echo "🏗️  Starting build from source..."
oc start-build $APP_NAME --from-dir=. --follow

# Create application if it doesn't exist
if ! oc get deployment/$APP_NAME &> /dev/null; then
    echo "🚀 Creating application..."
    oc new-app $APP_NAME
    
    # Set environment variables
    oc set env deployment/$APP_NAME \
        FLASK_APP=app.py \
        FLASK_RUN_HOST=0.0.0.0 \
        FLASK_RUN_PORT=8080 \
        DATA_DIR=/app/data \
        FLASK_DEBUG=false
    
    # Create PVC for persistent storage
    oc create -f - <<EOF
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: ${APP_NAME}-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
EOF

    # Mount PVC
    oc set volume deployment/$APP_NAME \
        --add --type=pvc --claim-name=${APP_NAME}-pvc \
        --mount-path=/app/data
    
    # Add health checks
    oc set probe deployment/$APP_NAME \
        --liveness --get-url=http://:8080/health \
        --initial-delay-seconds=30 \
        --period-seconds=10
    
    oc set probe deployment/$APP_NAME \
        --readiness --get-url=http://:8080/ready \
        --initial-delay-seconds=5 \
        --period-seconds=5
    
    # Set resource limits
    oc set resources deployment/$APP_NAME \
        --requests=cpu=100m,memory=128Mi \
        --limits=cpu=500m,memory=512Mi
    
    # Expose service
    oc expose svc/$APP_NAME
else
    echo "🔄 Triggering deployment rollout..."
    oc rollout latest deployment/$APP_NAME
fi

# Wait for deployment
echo "⏳ Waiting for deployment to complete..."
oc rollout status deployment/$APP_NAME --timeout=300s

# Get application URL
ROUTE_URL=$(oc get route/$APP_NAME -o jsonpath='{.spec.host}' 2>/dev/null || echo "No route found")

echo ""
echo "🎉 Build and Deployment completed!"
echo "================================="
echo "📊 Application Status:"
oc get pods -l app=$APP_NAME
echo ""
if [ "$ROUTE_URL" != "No route found" ]; then
    echo "🌐 Application URL: https://$ROUTE_URL"
    echo "🔍 Health Check: https://$ROUTE_URL/health"
else
    echo "⚠️  No route found. Create one with: oc expose svc/$APP_NAME"
fi
echo ""
echo "📋 Management Commands:"
echo "  Logs:     oc logs -f deployment/$APP_NAME"
echo "  Scale:    oc scale deployment/$APP_NAME --replicas=2"
echo "  Debug:    oc rsh deployment/$APP_NAME"
echo "  Rebuild:  oc start-build $APP_NAME --from-dir=."