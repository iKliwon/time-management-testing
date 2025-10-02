# OpenShift Deployment Guide for Time Simulation System

## Prerequisites
- OpenShift cluster access
- `oc` CLI tool installed and logged in
- Container registry access (optional, for custom images)

## Quick Deployment

### Option 1: Direct Deployment (Recommended)
```bash
# Create new project
oc new-project time-simulation

# Create from Dockerfile (if you have the code in Git)
oc new-app https://github.com/your-username/time-simulation.git --context-dir=time --name=time-simulation

# Or create from local directory
oc new-build --binary --name=time-simulation --strategy=docker
oc start-build time-simulation --from-dir=. --follow

# Create deployment
oc new-app time-simulation --name=time-simulation-app

# Expose the service
oc expose svc/time-simulation-app
```

### Option 2: Using YAML Manifests
```bash
# Apply all configurations
oc apply -f openshift-deployment.yaml
oc apply -f openshift-build.yaml
```

## Configuration Steps

### 1. Environment Variables
Set required environment variables:
```bash
oc set env deployment/time-simulation-app \
  FLASK_APP=app.py \
  FLASK_RUN_HOST=0.0.0.0 \
  FLASK_RUN_PORT=8080 \
  DATA_DIR=/app/data \
  FLASK_DEBUG=false
```

### 2. Persistent Storage
The application uses SQLite and needs persistent storage:
```bash
# Create PVC (if not using YAML)
oc create -f - <<EOF
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: time-simulation-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
EOF

# Mount to deployment
oc set volume deployment/time-simulation-app \
  --add --type=pvc --claim-name=time-simulation-pvc \
  --mount-path=/app/data
```

### 3. Security Context
Ensure the app runs with proper security:
```bash
oc patch deployment/time-simulation-app -p '{
  "spec": {
    "template": {
      "spec": {
        "securityContext": {
          "runAsUser": 1001,
          "runAsGroup": 0,
          "fsGroup": 0
        }
      }
    }
  }
}'
```

### 4. Health Checks
Add health checks for better reliability:
```bash
oc set probe deployment/time-simulation-app \
  --liveness --get-url=http://:8080/ \
  --initial-delay-seconds=30 \
  --period-seconds=10

oc set probe deployment/time-simulation-app \
  --readiness --get-url=http://:8080/ \
  --initial-delay-seconds=5 \
  --period-seconds=5
```

## Resource Management

### Set Resource Limits
```bash
oc set resources deployment/time-simulation-app \
  --requests=cpu=100m,memory=128Mi \
  --limits=cpu=500m,memory=512Mi
```

### Auto-scaling (Optional)
```bash
oc autoscale deployment/time-simulation-app \
  --min=1 --max=3 --cpu-percent=80
```

## Monitoring and Troubleshooting

### Check Application Status
```bash
# Check pods
oc get pods -l app=time-simulation

# Check logs
oc logs -f deployment/time-simulation-app

# Check events
oc get events --sort-by=.metadata.creationTimestamp

# Check route
oc get route
```

### Debug Issues
```bash
# Enter pod for debugging
oc rsh deployment/time-simulation-app

# Check database
ls -la /app/data/

# Check environment
env | grep FLASK
```

## Security Considerations

### 1. Network Policies (Optional)
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: time-simulation-netpol
spec:
  podSelector:
    matchLabels:
      app: time-simulation
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: router
    ports:
    - protocol: TCP
      port: 8080
```

### 2. Service Account (Optional)
```bash
oc create serviceaccount time-simulation-sa
oc set serviceaccount deployment/time-simulation-app time-simulation-sa
```

## Backup and Maintenance

### Database Backup
```bash
# Create backup job
oc create job backup-db --from=cronjob/backup-schedule
```

### Application Updates
```bash
# Trigger new build
oc start-build time-simulation

# Rolling update
oc rollout latest deployment/time-simulation-app

# Rollback if needed
oc rollout undo deployment/time-simulation-app
```

## URL Access
After deployment, your application will be available at:
```
https://time-simulation-route-time-simulation.apps.your-cluster.com
```

## Environment-Specific Configuration

### Development
```bash
oc set env deployment/time-simulation-app FLASK_DEBUG=true
```

### Production
```bash
oc set env deployment/time-simulation-app \
  FLASK_DEBUG=false \
  SECRET_KEY=your-production-secret-key
```

## Troubleshooting Common Issues

### Issue: Pod CrashLoopBackOff
```bash
# Check pod logs
oc logs -f pod/time-simulation-app-xxx

# Common causes:
# 1. Port conflict - ensure FLASK_RUN_PORT=8080
# 2. Permissions - check runAsUser: 1001
# 3. Missing dependencies - check Dockerfile
```

### Issue: Database Permission Denied
```bash
# Check volume mount
oc describe pod/time-simulation-app-xxx

# Ensure proper ownership
oc rsh deployment/time-simulation-app
chown -R 1001:0 /app/data
```

### Issue: Route Not Working
```bash
# Check route configuration
oc describe route/time-simulation-route

# Ensure service is running
oc get svc
```

## Next Steps
1. Access your application via the OpenShift route
2. Configure any additional settings through the web interface
3. Set up monitoring and alerting as needed
4. Configure backup schedules for the database