# Monitoring & Observability Guide

This guide covers the complete monitoring setup for the AI Agents Service using Prometheus, Grafana, and cAdvisor.

## 🎯 Overview

The monitoring stack provides:

- **Metrics Collection**: Prometheus scrapes metrics from the application
- **Visualization**: Grafana displays metrics in dashboards
- **Container Monitoring**: cAdvisor tracks Docker container resources
- **Alerting**: (Future) Alert rules based on metrics thresholds

## 🚀 Quick Start

### Start Monitoring Stack

```bash
# Start all services
docker-compose up -d

# Or start only monitoring services
docker-compose up -d prometheus grafana cadvisor
# or use Makefile
make monitoring
```

### Access Dashboards

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **cAdvisor**: http://localhost:8080
- **Application Metrics**: http://localhost:8000/metrics

## 📊 Prometheus

### Configuration

Prometheus is configured via `prometheus/prometheus.yml`:

```yaml
global:
  scrape_interval: 15s # Scrape metrics every 15 seconds
  evaluation_interval: 15s # Evaluate rules every 15 seconds

scrape_configs:
  - job_name: 'fastapi'
    metrics_path: '/metrics'
    static_configs:
      - targets: ['app:8000']

  - job_name: 'cadvisor'
    static_configs:
      - targets: ['cadvisor:8080']
```

### Available Metrics

#### HTTP Metrics

- `http_requests_total` - Counter of total HTTP requests
  - Labels: `method`, `endpoint`, `status`
- `http_request_duration_seconds` - Histogram of request durations
  - Labels: `method`, `endpoint`
- `http_requests_in_progress` - Gauge of active requests

#### Database Metrics

- `db_connections` - Gauge of active database connections

#### System Metrics (from cAdvisor)

- Container CPU usage
- Container memory usage
- Network I/O
- Filesystem usage

### Useful PromQL Queries

#### Request Rate

```promql
# Requests per second
rate(http_requests_total[1m])

# Requests per second by endpoint
sum by (endpoint) (rate(http_requests_total[5m]))
```

#### Response Time

```promql
# 95th percentile response time
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Average response time
rate(http_request_duration_seconds_sum[1m]) / rate(http_request_duration_seconds_count[1m])

# 50th percentile (median)
histogram_quantile(0.50, rate(http_request_duration_seconds_bucket[5m]))

# 99th percentile
histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))
```

#### Error Rate

```promql
# Error rate (5xx errors)
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m])) * 100

# Client error rate (4xx errors)
sum(rate(http_requests_total{status=~"4.."}[5m])) / sum(rate(http_requests_total[5m])) * 100
```

#### Latency by Endpoint

```promql
# Average latency by endpoint
sum by (endpoint) (rate(http_request_duration_seconds_sum[5m]))
/
sum by (endpoint) (rate(http_request_duration_seconds_count[5m]))
```

### Prometheus UI

Access Prometheus at http://localhost:9090

Key features:

- **Graph**: Execute PromQL queries and view results
- **Alerts**: View active alerts (when configured)
- **Status > Targets**: Check if scrape targets are up
- **Status > Configuration**: View current Prometheus config

## 📈 Grafana

### First Time Setup

1. **Access Grafana**: http://localhost:3000
2. **Login**:
   - Username: `admin`
   - Password: `admin`
3. **Change Password**: (Optional but recommended)

The Prometheus datasource and dashboards are automatically configured!

### Pre-configured Dashboards

#### AI Agents Service Metrics

Dashboard UID: `ai-agents-metrics`

**Panels**:

1. **HTTP Request Rate** - Requests per second over time
2. **HTTP Request Duration (p95)** - 95th percentile response time
3. **HTTP Request Duration (Average)** - Mean response time
4. **Total Requests** - Counter of all requests
5. **Error Rate** - Percentage of 5xx errors (color-coded)
6. **Database Connections** - Active DB connections
7. **Requests by Endpoint** - Traffic distribution
8. **Requests by Status Code** - Status code breakdown

**Features**:

- Auto-refresh every 10 seconds
- Time range selector (last 5m, 15m, 1h, 6h, 24h)
- Filterable by endpoint, method, status
- Color-coded thresholds for error rates

### Creating Custom Dashboards

1. Go to **Dashboards > New Dashboard**
2. Click **Add visualization**
3. Select **Prometheus** as data source
4. Enter PromQL query
5. Configure visualization type (Graph, Stat, Table, etc.)
6. Add panel to dashboard

**Example Panel Configuration**:

```json
{
  "title": "Request Rate by Endpoint",
  "targets": [
    {
      "expr": "sum by (endpoint) (rate(http_requests_total[5m]))",
      "legendFormat": "{{endpoint}}"
    }
  ],
  "type": "graph"
}
```

### Dashboard Best Practices

- **Use consistent time ranges** across panels
- **Add descriptions** to panels for clarity
- **Use template variables** for dynamic filtering
- **Set appropriate refresh intervals** (5s, 10s, 30s)
- **Add thresholds** for alerting visual cues
- **Group related metrics** in rows

## 🐳 cAdvisor

### Container Monitoring

Access cAdvisor at http://localhost:8080

**Available Metrics**:

- CPU usage (total and per-container)
- Memory usage and limits
- Network I/O (bytes sent/received)
- Filesystem usage
- Container processes

**View Container Metrics**:

1. Go to http://localhost:8080/docker
2. Click on a container name
3. View real-time metrics and historical data

**PromQL for Container Metrics**:

```promql
# Container CPU usage
rate(container_cpu_usage_seconds_total{name="ai-agents-app"}[5m])

# Container memory usage
container_memory_usage_bytes{name="ai-agents-app"}

# Container network received bytes
rate(container_network_receive_bytes_total{name="ai-agents-app"}[5m])
```

## 🔔 Adding Custom Metrics

### 1. Define Metrics

In `src/core/metrics.py`:

```python
from prometheus_client import Counter, Histogram, Gauge, Summary

# Counter - monotonically increasing value
user_registrations_total = Counter(
    "user_registrations_total",
    "Total number of user registrations",
    ["registration_type"]  # Labels for segmentation
)

# Histogram - observations bucketed by configurable values
llm_inference_duration = Histogram(
    "llm_inference_duration_seconds",
    "LLM inference duration in seconds",
    ["model", "provider"],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]  # Response time buckets
)

# Gauge - value that can go up or down
active_sessions = Gauge(
    "active_sessions",
    "Number of currently active sessions"
)

# Summary - similar to histogram but calculates quantiles
request_size = Summary(
    "request_size_bytes",
    "Request size in bytes"
)
```

### 2. Record Metrics

In your application code:

```python
from src.core.metrics import (
    user_registrations_total,
    llm_inference_duration,
    active_sessions
)
import time

# Increment counter
user_registrations_total.labels(registration_type="email").inc()

# Time operations with context manager
with llm_inference_duration.labels(model="gpt-4", provider="openai").time():
    result = await call_llm(prompt)

# Or manually
start = time.time()
result = await call_llm(prompt)
llm_inference_duration.labels(model="gpt-4", provider="openai").observe(
    time.time() - start
)

# Set gauge value
active_sessions.set(get_active_session_count())

# Increment/decrement gauge
active_sessions.inc()  # Add 1
active_sessions.dec()  # Subtract 1
```

### 3. Create Grafana Panel

Add a new panel with PromQL query:

```promql
# Registration rate
rate(user_registrations_total[5m])

# LLM inference p95 latency
histogram_quantile(0.95, rate(llm_inference_duration_seconds_bucket[5m]))

# Active sessions
active_sessions
```

## 🎨 Metric Types Explained

### Counter

- **Use for**: Events that only increase (requests, errors, registrations)
- **Example**: `http_requests_total`, `user_registrations_total`
- **PromQL**: Use `rate()` or `increase()` functions

### Gauge

- **Use for**: Values that can go up or down (connections, memory, queue size)
- **Example**: `db_connections`, `active_sessions`
- **PromQL**: Use directly or with `avg_over_time()`

### Histogram

- **Use for**: Distribution of values (response times, request sizes)
- **Example**: `http_request_duration_seconds`
- **PromQL**: Use `histogram_quantile()` for percentiles

### Summary

- **Use for**: Similar to histogram but pre-calculated quantiles
- **Example**: Request latency with built-in percentiles
- **PromQL**: Access quantiles directly (e.g., `_sum`, `_count`)

## 🚨 Alerting (Future Enhancement)

### Alert Rules

Create `prometheus/alerts.yml`:

```yaml
groups:
  - name: api_alerts
    rules:
      - alert: HighErrorRate
        expr: sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m])) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: 'High error rate detected'
          description: 'Error rate is {{ $value | humanizePercentage }}'

      - alert: HighResponseTime
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: 'High response time'
          description: '95th percentile response time is {{ $value }}s'
```

### Notification Channels

Configure in Grafana:

1. Go to **Alerting > Notification channels**
2. Add channel (Email, Slack, PagerDuty, Webhook)
3. Test notification
4. Link to alert rules

## 📋 Monitoring Checklist

### Daily Checks

- [ ] Check error rate < 1%
- [ ] Verify p95 response time < 2s
- [ ] Monitor database connections
- [ ] Check container resource usage

### Weekly Reviews

- [ ] Review traffic patterns
- [ ] Analyze slow endpoints
- [ ] Check for memory leaks
- [ ] Review alert history

### Monthly Analysis

- [ ] Capacity planning (traffic trends)
- [ ] Performance optimization opportunities
- [ ] Update alert thresholds if needed
- [ ] Archive old dashboards

## 🔧 Troubleshooting

### Prometheus Not Scraping Metrics

**Check target status**:

1. Go to http://localhost:9090/targets
2. Look for "app:8000" target
3. Check if state is "UP"

**Common issues**:

- App not exposing `/metrics` endpoint
- Network connectivity between containers
- App not in same Docker network

**Fix**:

```bash
# Check if metrics endpoint works
curl http://localhost:8000/metrics

# Check Docker network
docker network inspect ai-agents-network

# Restart Prometheus
docker-compose restart prometheus
```

### Grafana Shows No Data

**Verify Prometheus datasource**:

1. Go to **Configuration > Data sources**
2. Click on **Prometheus**
3. Click **Test** button
4. Should show "Data source is working"

**Check query**:

- Verify PromQL syntax
- Check time range (data might be outside range)
- Verify metric names exist in Prometheus

### High Memory Usage

**Check cAdvisor**: http://localhost:8080

- Identify which container is using memory
- Look for memory leaks
- Check for unbounded caches

**Investigate**:

```bash
# Check container stats
docker stats

# Check logs for memory issues
docker-compose logs app | grep -i memory
```

## 📚 Additional Resources

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [PromQL Cheat Sheet](https://promlabs.com/promql-cheat-sheet/)
- [Metric Types](https://prometheus.io/docs/concepts/metric_types/)
- [Best Practices](https://prometheus.io/docs/practices/naming/)
