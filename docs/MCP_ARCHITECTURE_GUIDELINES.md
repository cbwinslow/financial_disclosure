# MCP Architecture Guidelines

This document establishes the architectural principles and standards for implementing Model Context Protocol (MCP) servers in the GovAnalysis platform.

## Core MCP Principles

### 1. **Modularity**
- Each MCP server must be self-contained and independently deployable
- Clear separation of concerns with single responsibility principle
- Minimal dependencies between servers
- Plugin-based architecture for easy extension

### 2. **Generalization**
- Generic interfaces that work across different data sources
- Abstract base classes for common patterns
- Configuration-driven behavior rather than hardcoded logic
- Extensible design patterns

### 3. **Portability**
- Container-ready with minimal external dependencies
- Environment-agnostic configuration
- Cross-platform compatibility
- Easy deployment across different infrastructures

### 4. **Scalability**
- Horizontal scaling support through stateless design
- Vertical scaling through resource optimization
- Load balancing and distributed processing capabilities
- Performance monitoring and auto-scaling triggers

### 5. **Interchangeability**
- Standardized interfaces for server replacement
- Plugin architecture for swapping implementations
- Backward compatibility for API changes
- Graceful degradation when services are unavailable

### 6. **Horizontal & Vertical Scaling**
- Stateless design for horizontal scaling
- Resource-efficient for vertical scaling
- Database connection pooling and optimization
- Caching strategies for performance

## MCP Server Architecture Standards

### 1. **Server Interface Design**

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, AsyncGenerator
from dataclasses import dataclass
import asyncio
from contextlib import asynccontextmanager


@dataclass
class ServerCapabilities:
    """Standard server capabilities interface"""
    name: str
    version: str
    description: str
    tools: List[str]
    dependencies: List[str]
    config_schema: Dict[str, Any]


@dataclass
class ServerHealth:
    """Standard server health interface"""
    status: str  # 'healthy', 'degraded', 'unhealthy'
    uptime: float
    memory_usage: float
    cpu_usage: float
    active_connections: int
    last_error: Optional[str] = None


class BaseMCPService(ABC):
    """Base MCP service interface following MCP standards"""
    
    @abstractmethod
    async def get_capabilities(self) -> ServerCapabilities:
        """Get server capabilities and metadata"""
        pass
    
    @abstractmethod
    async def health_check(self) -> ServerHealth:
        """Perform health check and return status"""
        pass
    
    @abstractmethod
    async def start(self) -> bool:
        """Start the server"""
        pass
    
    @abstractmethod
    async def stop(self) -> bool:
        """Stop the server"""
        pass
    
    @abstractmethod
    async def get_config(self) -> Dict[str, Any]:
        """Get current configuration"""
        pass
    
    @abstractmethod
    async def update_config(self, config: Dict[str, Any]) -> bool:
        """Update server configuration"""
        pass


class MCPTool(ABC):
    """Base MCP tool interface"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description"""
        pass
    
    @property
    @abstractmethod
    def input_schema(self) -> Dict[str, Any]:
        """Tool input schema"""
        pass
    
    @property
    @abstractmethod
    def output_schema(self) -> Dict[str, Any]:
        """Tool output schema"""
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute the tool with given parameters"""
        pass
```

### 2. **Configuration Management**

```python
from typing import Dict, Any, Optional
from dataclasses import dataclass
import os
import json
from pathlib import Path


@dataclass
class MCPConfig:
    """Standard MCP configuration structure"""
    server_name: str
    version: str
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    log_level: str = "INFO"
    max_concurrent_requests: int = 100
    timeout: int = 30
    retry_attempts: int = 3
    retry_delay: float = 1.0
    cache_ttl: int = 3600
    rate_limit: Optional[Dict[str, int]] = None
    dependencies: List[str] = None
    
    @classmethod
    def from_env(cls, prefix: str = "") -> "MCPConfig":
        """Load configuration from environment variables"""
        config_dict = {}
        for field in cls.__dataclass_fields__:
            env_var = f"{prefix.upper()}_{field.upper()}" if prefix else field.upper()
            value = os.getenv(env_var)
            if value is not None:
                # Type conversion based on field type
                field_type = cls.__dataclass_fields__[field].type
                if field_type == bool:
                    value = value.lower() in ('true', '1', 'yes', 'on')
                elif field_type == int:
                    value = int(value)
                elif field_type == dict:
                    value = json.loads(value) if isinstance(value, str) else value
                elif field_type == list:
                    value = value.split(',') if isinstance(value, str) else value
                config_dict[field] = value
        
        return cls(**config_dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}
    
    def save(self, path: str) -> None:
        """Save configuration to file"""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load(cls, path: str) -> "MCPConfig":
        """Load configuration from file"""
        with open(path, 'r') as f:
            config_dict = json.load(f)
        return cls(**config_dict)
```

### 3. **Error Handling & Resilience**

```python
from enum import Enum
from typing import Optional, Dict, Any
import logging
from dataclasses import dataclass


class ErrorType(str, Enum):
    """Standard error types for MCP servers"""
    VALIDATION_ERROR = "validation_error"
    AUTHENTICATION_ERROR = "authentication_error"
    AUTHORIZATION_ERROR = "authorization_error"
    NOT_FOUND = "not_found"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SERVICE_UNAVAILABLE = "service_unavailable"
    TIMEOUT = "timeout"
    INTERNAL_ERROR = "internal_error"
    DEPENDENCY_ERROR = "dependency_error"


@dataclass
class MCPErrors:
    """Standard error response structure"""
    error_type: ErrorType
    message: str
    details: Optional[Dict[str, Any]] = None
    retryable: bool = False
    suggested_action: Optional[str] = None


class MCPErrorHandler:
    """Standard error handling for MCP servers"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    async def handle_error(self, error: Exception, context: str = "") -> MCPErrors:
        """Handle errors and return standardized error response"""
        error_type = self._classify_error(error)
        message = str(error)
        
        self.logger.error(f"{context}: {error_type.value} - {message}")
        
        return MCPErrors(
            error_type=error_type,
            message=message,
            retryable=self._is_retryable(error),
            suggested_action=self._get_suggested_action(error_type)
        )
    
    def _classify_error(self, error: Exception) -> ErrorType:
        """Classify error into standard types"""
        error_str = str(error).lower()
        
        if "validation" in error_str or "invalid" in error_str:
            return ErrorType.VALIDATION_ERROR
        elif "auth" in error_str or "unauthorized" in error_str:
            return ErrorType.AUTHENTICATION_ERROR
        elif "forbidden" in error_str:
            return ErrorType.AUTHORIZATION_ERROR
        elif "not found" in error_str or "404" in str(error):
            return ErrorType.NOT_FOUND
        elif "rate limit" in error_str or "429" in str(error):
            return ErrorType.RATE_LIMIT_EXCEEDED
        elif "timeout" in error_str or "504" in str(error):
            return ErrorType.TIMEOUT
        elif "connection" in error_str or "network" in error_str:
            return ErrorType.SERVICE_UNAVAILABLE
        else:
            return ErrorType.INTERNAL_ERROR
    
    def _is_retryable(self, error: Exception) -> bool:
        """Determine if error is retryable"""
        error_type = self._classify_error(error)
        return error_type in [
            ErrorType.SERVICE_UNAVAILABLE,
            ErrorType.TIMEOUT,
            ErrorType.DEPENDENCY_ERROR
        ]
    
    def _get_suggested_action(self, error_type: ErrorType) -> Optional[str]:
        """Get suggested action for error type"""
        actions = {
            ErrorType.VALIDATION_ERROR: "Check input parameters and try again",
            ErrorType.AUTHENTICATION_ERROR: "Verify API keys and authentication credentials",
            ErrorType.AUTHORIZATION_ERROR: "Check permissions and access rights",
            ErrorType.NOT_FOUND: "Verify resource exists and check resource ID",
            ErrorType.RATE_LIMIT_EXCEEDED: "Wait and retry, or check rate limit configuration",
            ErrorType.SERVICE_UNAVAILABLE: "Check service status and try again later",
            ErrorType.TIMEOUT: "Increase timeout or check network connectivity",
            ErrorType.DEPENDENCY_ERROR: "Check dependent services and try again"
        }
        return actions.get(error_type)
```

### 4. **Monitoring & Observability**

```python
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import time
import asyncio
from enum import Enum


class MetricType(str, Enum):
    """Standard metric types"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"


@dataclass
class Metric:
    """Standard metric structure"""
    name: str
    value: float
    type: MetricType
    tags: Dict[str, str]
    timestamp: datetime


class MCPMetrics:
    """Standard metrics collection for MCP servers"""
    
    def __init__(self, server_name: str):
        self.server_name = server_name
        self.metrics: Dict[str, Metric] = {}
        self.start_time = time.time()
    
    def record_counter(self, name: str, value: float = 1.0, tags: Dict[str, str] = None):
        """Record a counter metric"""
        metric = Metric(
            name=name,
            value=value,
            type=MetricType.COUNTER,
            tags=tags or {},
            timestamp=datetime.now()
        )
        self.metrics[name] = metric
    
    def record_gauge(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record a gauge metric"""
        metric = Metric(
            name=name,
            value=value,
            type=MetricType.GAUGE,
            tags=tags or {},
            timestamp=datetime.now()
        )
        self.metrics[name] = metric
    
    def record_timer(self, name: str, duration: float, tags: Dict[str, str] = None):
        """Record a timer metric"""
        metric = Metric(
            name=name,
            value=duration,
            type=MetricType.TIMER,
            tags=tags or {},
            timestamp=datetime.now()
        )
        self.metrics[name] = metric
    
    def get_uptime(self) -> float:
        """Get server uptime in seconds"""
        return time.time() - self.start_time
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get all metrics in standard format"""
        return {
            "server_name": self.server_name,
            "uptime": self.get_uptime(),
            "metrics": {k: v.__dict__ for k, v in self.metrics.items()}
        }


class MCPTracing:
    """Standard tracing for MCP servers"""
    
    def __init__(self, server_name: str):
        self.server_name = server_name
        self.trace_id_counter = 0
    
    def generate_trace_id(self) -> str:
        """Generate unique trace ID"""
        self.trace_id_counter += 1
        return f"{self.server_name}-{int(time.time())}-{self.trace_id_counter}"
    
    def trace_function(self, func_name: str):
        """Decorator for function tracing"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                trace_id = self.generate_trace_id()
                start_time = time.time()
                
                try:
                    result = await func(*args, **kwargs)
                    duration = time.time() - start_time
                    
                    # Log successful execution
                    print(f"TRACE {trace_id}: {func_name} completed in {duration:.3f}s")
                    return result
                
                except Exception as e:
                    duration = time.time() - start_time
                    # Log failed execution
                    print(f"TRACE {trace_id}: {func_name} failed after {duration:.3f}s - {e}")
                    raise
            
            return wrapper
        return decorator
```

### 5. **Caching & Performance**

```python
from typing import Any, Optional, Dict, List
from dataclasses import dataclass
from datetime import datetime, timedelta
import asyncio
import hashlib
import json
from abc import ABC, abstractmethod


@dataclass
class CacheEntry:
    """Standard cache entry structure"""
    key: str
    value: Any
    created_at: datetime
    expires_at: Optional[datetime]
    access_count: int = 0
    last_accessed: datetime = None


class CacheStrategy(ABC):
    """Abstract cache strategy interface"""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        pass
    
    @abstractmethod
    async def clear(self) -> bool:
        """Clear all cache entries"""
        pass


class InMemoryCache(CacheStrategy):
    """In-memory cache implementation"""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache: Dict[str, CacheEntry] = {}
        self.access_lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        async with self.access_lock:
            if key not in self.cache:
                return None
            
            entry = self.cache[key]
            
            # Check expiration
            if entry.expires_at and entry.expires_at < datetime.now():
                del self.cache[key]
                return None
            
            # Update access statistics
            entry.access_count += 1
            entry.last_accessed = datetime.now()
            
            return entry.value
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache"""
        async with self.access_lock:
            # Evict oldest entries if cache is full
            if len(self.cache) >= self.max_size:
                await self._evict_lru()
            
            expires_at = None
            if ttl:
                expires_at = datetime.now() + timedelta(seconds=ttl)
            elif self.default_ttl:
                expires_at = datetime.now() + timedelta(seconds=self.default_ttl)
            
            self.cache[key] = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                expires_at=expires_at
            )
            
            return True
    
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        async with self.access_lock:
            if key in self.cache:
                del self.cache[key]
                return True
            return False
    
    async def clear(self) -> bool:
        """Clear all cache entries"""
        async with self.access_lock:
            self.cache.clear()
            return True
    
    async def _evict_lru(self):
        """Evict least recently used entry"""
        if not self.cache:
            return
        
        # Find LRU entry
        lru_key = min(self.cache.keys(), key=lambda k: self.cache[k].last_accessed or self.cache[k].created_at)
        del self.cache[lru_key]


class CacheManager:
    """Cache manager with multiple strategies"""
    
    def __init__(self):
        self.strategies: Dict[str, CacheStrategy] = {}
        self.default_strategy: Optional[str] = None
    
    def register_strategy(self, name: str, strategy: CacheStrategy, is_default: bool = False):
        """Register a cache strategy"""
        self.strategies[name] = strategy
        if is_default:
            self.default_strategy = name
    
    async def get(self, key: str, strategy: Optional[str] = None) -> Optional[Any]:
        """Get value using specified or default strategy"""
        strategy_name = strategy or self.default_strategy
        if strategy_name not in self.strategies:
            raise ValueError(f"Unknown cache strategy: {strategy_name}")
        
        return await self.strategies[strategy_name].get(key)
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None, strategy: Optional[str] = None) -> bool:
        """Set value using specified or default strategy"""
        strategy_name = strategy or self.default_strategy
        if strategy_name not in self.strategies:
            raise ValueError(f"Unknown cache strategy: {strategy_name}")
        
        return await self.strategies[strategy_name].set(key, value, ttl)
    
    async def delete(self, key: str, strategy: Optional[str] = None) -> bool:
        """Delete value using specified or default strategy"""
        strategy_name = strategy or self.default_strategy
        if strategy_name not in self.strategies:
            raise ValueError(f"Unknown cache strategy: {strategy_name}")
        
        return await self.strategies[strategy_name].delete(key)
    
    async def clear(self, strategy: Optional[str] = None) -> bool:
        """Clear cache using specified or default strategy"""
        strategy_name = strategy or self.default_strategy
        if strategy_name not in self.strategies:
            raise ValueError(f"Unknown cache strategy: {strategy_name}")
        
        return await self.strategies[strategy_name].clear()
```

### 6. **Deployment & Scaling**

```yaml
# docker-compose.yml template for MCP servers
version: '3.8'

services:
  govinfo-server:
    build: ./gov_analysis/mcp/servers/govinfo_server
    ports:
      - "8001:8000"
    environment:
      - SERVER_NAME=govinfo
      - DEBUG=false
      - LOG_LEVEL=INFO
      - MAX_CONCURRENT_REQUESTS=100
      - TIMEOUT=30
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M

  sec-edgar-server:
    build: ./gov_analysis/mcp/servers/sec_edgar_server
    ports:
      - "8002:8000"
    environment:
      - SERVER_NAME=sec_edgar
      - DEBUG=false
      - LOG_LEVEL=INFO
      - MAX_CONCURRENT_REQUESTS=100
      - TIMEOUT=30
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M

  load-balancer:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - govinfo-server
      - sec-edgar-server
    deploy:
      replicas: 1
      resources:
        limits:
          cpus: '0.25'
          memory: 256M
```

```yaml
# kubernetes-deployment.yml template
apiVersion: apps/v1
kind: Deployment
metadata:
  name: govinfo-server
  labels:
    app: govinfo-server
spec:
  replicas: 3
  selector:
    matchLabels:
      app: govinfo-server
  template:
    metadata:
      labels:
        app: govinfo-server
    spec:
      containers:
      - name: govinfo-server
        image: gov-analysis/govinfo-server:latest
        ports:
        - containerPort: 8000
        env:
        - name: SERVER_NAME
          value: "govinfo"
        - name: DEBUG
          value: "false"
        - name: LOG_LEVEL
          value: "INFO"
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: govinfo-service
spec:
  selector:
    app: govinfo-server
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

## MCP Server Implementation Checklist

### ✅ **Modularity Requirements**
- [ ] Each server is independently deployable
- [ ] Clear separation of concerns
- [ ] Minimal dependencies between servers
- [ ] Plugin-based architecture for extensions

### ✅ **Generalization Requirements**
- [ ] Generic interfaces for different data sources
- [ ] Abstract base classes for common patterns
- [ ] Configuration-driven behavior
- [ ] Extensible design patterns

### ✅ **Portability Requirements**
- [ ] Container-ready implementation
- [ ] Environment-agnostic configuration
- [ ] Cross-platform compatibility
- [ ] Easy deployment across infrastructures

### ✅ **Scalability Requirements**
- [ ] Stateless design for horizontal scaling
- [ ] Resource-efficient for vertical scaling
- [ ] Load balancing support
- [ ] Performance monitoring and auto-scaling

### ✅ **Interchangeability Requirements**
- [ ] Standardized interfaces for server replacement
- [ ] Plugin architecture for swapping implementations
- [ ] Backward compatibility for API changes
- [ ] Graceful degradation when services unavailable

### ✅ **Performance Requirements**
- [ ] Efficient resource usage
- [ ] Proper caching strategies
- [ ] Connection pooling
- [ ] Rate limiting and throttling

### ✅ **Observability Requirements**
- [ ] Comprehensive logging
- [ ] Metrics collection
- [ ] Health checks
- [ ] Distributed tracing

### ✅ **Security Requirements**
- [ ] Authentication and authorization
- [ ] Input validation and sanitization
- [ ] Rate limiting and DDoS protection
- [ ] Secure configuration management

This MCP architecture ensures that all servers in the GovAnalysis platform are modular, scalable, portable, and follow industry best practices for microservice architecture.