# Flask Logging Demo for Azure Container Apps

A simple Flask application designed for testing Azure Container Apps deployment and logging capabilities. The app includes comprehensive logging to stdout that Azure can capture and route to Azure Monitor/Log Analytics.

## Features

- **Simple Flask API** with multiple endpoints
- **Comprehensive logging** to stdout (Azure Container Apps compatible)
- **Containerized** with Docker for easy deployment
- **Health checks** included
- **Production-ready** with Gunicorn WSGI server

## Endpoints

- `GET /` - Health check endpoint
- `GET /check` - Main endpoint that logs numbers 1-1000 + additional log statements
- `GET /logs/test` - Tests different log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)

## Quick Start

### Local Development (Python)

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

The app will be available at `http://localhost:5000`

### Local Development (Docker)

```bash
# Build the image
docker build -t flask-logging-demo .

# Run the container
docker run -p 8000:8000 flask-logging-demo
```

The app will be available at `http://localhost:8000`

### Local Development (Docker Compose)

```bash
# Start with docker-compose
docker-compose up --build

# Stop
docker-compose down
```

## Azure Container Apps Deployment

### Prerequisites

- Azure CLI installed and logged in
- Azure Container Registry (ACR) or Docker Hub account
- Azure subscription with Container Apps enabled

### Step 1: Build and Push Image

```bash
# Option A: Using Azure Container Registry
az acr login --name your-registry-name
docker build -t your-registry-name.azurecr.io/flask-logging-demo:latest .
docker push your-registry-name.azurecr.io/flask-logging-demo:latest

# Option B: Using Docker Hub
docker build -t your-dockerhub-username/flask-logging-demo:latest .
docker push your-dockerhub-username/flask-logging-demo:latest
```

### Step 2: Create Container App Environment

```bash
# Create resource group
az group create --name rg-flask-demo --location eastus

# Create Container Apps environment
az containerapp env create \
  --name flask-demo-env \
  --resource-group rg-flask-demo \
  --location eastus
```

### Step 3: Deploy Container App

```bash
# Deploy the container app
az containerapp create \
  --name flask-logging-demo \
  --resource-group rg-flask-demo \
  --environment flask-demo-env \
  --image your-registry-name.azurecr.io/flask-logging-demo:latest \
  --target-port 8000 \
  --ingress 'external' \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 0.5 \
  --memory 1Gi \
  --env-vars ENVIRONMENT=production
```

### Step 4: Configure Logging (Optional)

Enable Log Analytics workspace for advanced logging:

```bash
# Create Log Analytics workspace
az monitor log-analytics workspace create \
  --resource-group rg-flask-demo \
  --workspace-name flask-demo-logs \
  --location eastus

# Get workspace ID and key
WORKSPACE_ID=$(az monitor log-analytics workspace show \
  --resource-group rg-flask-demo \
  --workspace-name flask-demo-logs \
  --query customerId -o tsv)

WORKSPACE_KEY=$(az monitor log-analytics workspace get-shared-keys \
  --resource-group rg-flask-demo \
  --workspace-name flask-demo-logs \
  --query primarySharedKey -o tsv)

# Update container app environment with logging
az containerapp env update \
  --name flask-demo-env \
  --resource-group rg-flask-demo \
  --logs-destination log-analytics \
  --logs-workspace-id $WORKSPACE_ID \
  --logs-workspace-key $WORKSPACE_KEY
```

## Testing the Deployment

Once deployed, test your endpoints:

```bash
# Get the app URL
APP_URL=$(az containerapp show \
  --name flask-logging-demo \
  --resource-group rg-flask-demo \
  --query properties.configuration.ingress.fqdn -o tsv)

# Test endpoints
curl https://$APP_URL/
curl https://$APP_URL/check
curl https://$APP_URL/logs/test
```

## Viewing Logs in Azure

### Option 1: Azure CLI

```bash
# View recent logs
az containerapp logs show \
  --name flask-logging-demo \
  --resource-group rg-flask-demo \
  --follow
```

### Option 2: Azure Portal

1. Go to Azure Portal → Container Apps
2. Select your app → Monitoring → Log stream
3. Or use Logs (Analytics) for advanced querying

### Option 3: Log Analytics Queries

If you configured Log Analytics, you can run KQL queries:

```kql
ContainerAppConsoleLogs_CL
| where ContainerName_s == "flask-logging-demo"
| where TimeGenerated > ago(1h)
| order by TimeGenerated desc
```

## Log Analysis Examples

The app generates various types of logs perfect for testing:

- **INFO logs**: General application flow
- **WARNING logs**: Test warning conditions  
- **ERROR logs**: Test error handling (simulated)
- **Performance logs**: Execution timing
- **Structured logs**: JSON-formatted logs for analytics

### Sample Log Analytics Queries

```kql
// Count log levels
ContainerAppConsoleLogs_CL
| where ContainerName_s == "flask-logging-demo"
| extend LogLevel = extract(@"- (\w+) -", 1, Log_s)
| summarize count() by LogLevel

// Performance analysis
ContainerAppConsoleLogs_CL
| where ContainerName_s == "flask-logging-demo"
| where Log_s contains "execution completed"
| extend ExecutionTime = extract(@"(\d+\.\d+) seconds", 1, Log_s)
| project TimeGenerated, ExecutionTime
```

## Environment Variables

- `PORT` - Port number (default: 8000)
- `FLASK_ENV` - Flask environment (development/production)
- `FLASK_DEBUG` - Enable Flask debug mode (true/false)
- `ENVIRONMENT` - Custom environment identifier

## File Structure

```
sample_backend/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── Dockerfile         # Container definition
├── docker-compose.yml # Local development
├── .dockerignore      # Docker ignore rules
└── README.md          # This file
```

## Monitoring and Alerting

Consider setting up:

1. **Application Insights** for APM
2. **Azure Monitor alerts** for error rates
3. **Log Analytics alerts** for specific log patterns
4. **Health check monitoring** for uptime

## Scaling Configuration

The Container App is configured with:
- Min replicas: 1
- Max replicas: 3
- CPU: 0.5 cores
- Memory: 1 GB

Adjust based on your needs:

```bash
az containerapp update \
  --name flask-logging-demo \
  --resource-group rg-flask-demo \
  --min-replicas 2 \
  --max-replicas 10 \
  --cpu 1.0 \
  --memory 2Gi
```

## Troubleshooting

### Common Issues

1. **Container won't start**: Check logs with `az containerapp logs show`
2. **Can't access app**: Verify ingress is set to 'external'
3. **Logs not appearing**: Check if Log Analytics is properly configured
4. **Poor performance**: Consider increasing CPU/memory or replica count

### Debug Commands

```bash
# Check app status
az containerapp show --name flask-logging-demo --resource-group rg-flask-demo

# View recent logs
az containerapp logs show --name flask-logging-demo --resource-group rg-flask-demo --tail 50

# Check resource usage
az containerapp revision list --name flask-logging-demo --resource-group rg-flask-demo
```

## Cleanup

To remove all resources:

```bash
az group delete --name rg-flask-demo --yes --no-wait
```

---

This setup provides a solid foundation for learning Azure Container Apps deployment and logging capabilities. The comprehensive logging will help you understand how to capture and analyze application logs in Azure's container platform.