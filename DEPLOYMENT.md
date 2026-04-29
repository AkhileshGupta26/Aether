# Aether Production Deployment Guide

## Overview
This guide covers deploying Aether to production with enterprise-grade security, monitoring, and reliability.

## Prerequisites
- Docker and Docker Compose installed
- Domain name configured
- SSL certificates (or use Let's Encrypt)
- MongoDB instance (or use the included MongoDB container)
- Supabase project for authentication
- GitHub OAuth application
- E2B API key for sandbox environments
- Anthropic API key for AI agents

## Environment Configuration

### 1. Create Environment File
```bash
cp .env.example .env
```

### 2. Configure Environment Variables
Edit `.env` with your production values:

```bash
# Database
MONGO_URL=mongodb://admin:your_password@mongodb:27017
MONGO_USERNAME=admin
MONGO_PASSWORD=your_secure_password
DB_NAME=aether_production

# Environment
ENVIRONMENT=production
CORS_ORIGINS=https://yourdomain.com

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=/app/logs/app.log

# Security
RATE_LIMIT_CALLS=100
RATE_LIMIT_PERIOD=60
MAX_REQUEST_SIZE=10485760
ALLOWED_HOSTS=yourdomain.com,api.yourdomain.com

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# GitHub OAuth
GITHUB_OAUTH_CLIENT_ID=your_github_client_id
GITHUB_OAUTH_CLIENT_SECRET=your_github_client_secret

# AI Services
E2B_API_KEY=your_e2b_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key

# Build Configuration
BUILD_TIMEOUT_SECONDS=600
MAX_DEBUG_ITERATIONS=3

# Frontend
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_anon_key
```

## Deployment Steps

### 1. Build Docker Images
```bash
# Build backend image
docker build -t aether-backend:latest ./aether/backend

# Build frontend image
docker build -t aether-frontend:latest ./aether/frontend
```

### 2. Run Database Migrations
```bash
docker-compose run backend python -m db.migrations
```

### 3. Start Services
```bash
# Start all services
docker-compose up -d

# Check service status
docker-compose ps
```

### 4. Verify Deployment
```bash
# Check health endpoint
curl https://yourdomain.com/api/health

# Check detailed health
curl https://yourdomain.com/api/health/detailed

# Check metrics
curl https://yourdomain.com/api/metrics
```

## Security Hardening

### 1. SSL/TLS Configuration
Use Nginx reverse proxy with SSL:

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # Frontend
    location / {
        proxy_pass http://frontend:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Backend API
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 2. Firewall Configuration
```bash
# Allow only necessary ports
ufw allow 22/tcp    # SSH
ufw allow 80/tcp    # HTTP
ufw allow 443/tcp   # HTTPS
ufw enable
```

### 3. Secrets Management
- Use environment variables for all secrets
- Never commit secrets to version control
- Rotate secrets regularly
- Use secret management services (AWS Secrets Manager, HashiCorp Vault)

## Monitoring and Observability

### 1. Health Checks
```bash
# Basic health check
curl https://yourdomain.com/api/health

# Detailed health check
curl https://yourdomain.com/api/health/detailed
```

### 2. Metrics
```bash
# Get all metrics
curl https://yourdomain.com/api/metrics

# Reset metrics (use with caution)
curl -X POST https://yourdomain.com/api/metrics/reset
```

### 3. Logging
Logs are stored in `/app/logs/app.log` and can be viewed:

```bash
# View logs
docker-compose logs -f backend

# View specific service logs
docker-compose logs -f frontend
```

### 4. Monitoring Stack
Consider integrating with:
- Prometheus for metrics collection
- Grafana for visualization
- ELK Stack for log aggregation
- Sentry for error tracking

## Backup and Recovery

### 1. Database Backup
```bash
# Create backup
docker-compose exec backend python -c "
from db.backup import create_backup
import asyncio
asyncio.run(create_backup('$MONGO_URL', '$DB_NAME'))
"

# Restore from backup
docker-compose exec backend python -c "
from db.backup import restore_backup
import asyncio
asyncio.run(restore_backup('$MONGO_URL', '$DB_NAME', 'backup_dir'))
"
```

### 2. Automated Backups
Set up cron job for automated backups:

```bash
# Add to crontab
0 2 * * * cd /opt/aether && docker-compose exec -T backend python -c "from db.backup import create_backup; import asyncio; asyncio.run(create_backup('$MONGO_URL', '$DB_NAME'))"
```

## Scaling

### 1. Horizontal Scaling
```yaml
# In docker-compose.yml
backend:
  deploy:
    replicas: 3
  # ... other config

frontend:
  deploy:
    replicas: 2
  # ... other config
```

### 2. Load Balancing
Use Nginx or cloud load balancer to distribute traffic:

```nginx
upstream backend {
    least_conn;
    server backend-1:8000;
    server backend-2:8000;
    server backend-3:8000;
}
```

## Performance Optimization

### 1. Database Optimization
- Create appropriate indexes
- Use connection pooling (configured in `DatabaseManager`)
- Monitor slow queries

### 2. Caching
- Redis is included for caching
- Cache frequently accessed data
- Implement cache invalidation strategies

### 3. CDN
- Use CDN for static assets
- Enable gzip compression
- Implement browser caching

## Troubleshooting

### Common Issues

1. **Services won't start**
   ```bash
   # Check logs
   docker-compose logs

   # Check service status
   docker-compose ps
   ```

2. **Database connection issues**
   ```bash
   # Check MongoDB is running
   docker-compose exec mongodb mongosh --eval "db.adminCommand('ping')"

   # Check connection string
   echo $MONGO_URL
   ```

3. **High memory usage**
   ```bash
   # Check resource usage
   docker stats

   # Adjust container limits in docker-compose.yml
   ```

## Maintenance

### 1. Regular Updates
```bash
# Pull latest images
docker-compose pull

# Rebuild and restart
docker-compose up -d --build
```

### 2. Log Rotation
Configure log rotation in `/etc/logrotate.d/aether`:

```
/app/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
}
```

### 3. Security Updates
```bash
# Check for security updates
docker scan aether-backend:latest
docker scan aether-frontend:latest

# Update base images
docker pull python:3.11-slim
docker pull node:18-alpine
```

## CI/CD Pipeline

The project includes a GitHub Actions workflow (`.github/workflows/ci-cd.yml`) that:

1. Runs tests on every push
2. Performs security scanning
3. Builds Docker images
4. Deploys to production on main branch

Configure the following secrets in GitHub:
- `DOCKER_USERNAME`
- `DOCKER_PASSWORD`
- `DEPLOY_HOST`
- `DEPLOY_USER`
- `DEPLOY_SSH_KEY`
- `SLACK_WEBHOOK`

## Support and Monitoring

Set up alerts for:
- High error rates
- High response times
- Low health check success rates
- Disk space usage
- Memory usage

Recommended monitoring tools:
- Uptime monitoring (UptimeRobot, Pingdom)
- Application performance monitoring (New Relic, Datadog)
- Error tracking (Sentry, Rollbar)

## Disaster Recovery

1. **Regular Backups**: Daily automated backups
2. **Off-site Storage**: Store backups in multiple locations
3. **Recovery Testing**: Regularly test restore procedures
4. **Documentation**: Keep updated recovery procedures

## Compliance

Ensure compliance with:
- GDPR (data protection)
- SOC 2 (security)
- HIPAA (if handling health data)
- Industry-specific regulations

## Cost Optimization

1. **Right-size instances**: Use appropriate instance sizes
2. **Auto-scaling**: Scale based on demand
3. **Reserved instances**: Use reserved instances for predictable workloads
4. **Monitor costs**: Regularly review cloud costs

## Conclusion

This deployment guide provides a comprehensive approach to deploying Aether in production. Regular maintenance and monitoring are essential for ensuring reliability and security.

For additional support or questions, refer to the project documentation or contact the development team.