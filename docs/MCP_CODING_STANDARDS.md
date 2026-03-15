# MCP Coding Standards for Cline

This document defines the coding standards and architectural principles that Cline should enforce when developing MCP servers and related components for the GovAnalysis platform.

## Core MCP Principles

### 1. **Modularity Standards**

#### 1.1 Server Independence
- **Rule**: Each MCP server must be self-contained and independently deployable
- **Enforcement**: 
  - No hard dependencies between server implementations
  - Each server must have its own Dockerfile and configuration
  - Services must start and run without requiring other services
- **Example**:
```python
# ✅ CORRECT: Independent server
class GovInfoServer(BaseMCPService):
    def __init__(self, config: MCPConfig):
        self.config = config
        self.client = GovInfoClient(config.api_key)

# ❌ WRONG: Depends on other servers
class GovInfoServer(BaseMCPService):
    def __init__(self, sec_server: SECServer):  # Hard dependency
        self.sec_server = sec_server
```

#### 1.2 Single Responsibility
- **Rule**: Each server should have one clear purpose and responsibility
- **Enforcement**:
  - Server name should clearly indicate its purpose
  - Tools within server should be related to primary function
  - No mixing of unrelated data sources or functions
- **Example**:
```python
# ✅ CORRECT: Single purpose
class MarketDataServer(BaseMCPService):
    """Handles market data and stock prices"""
    tools = ["get_stock_prices", "get_market_news", "calculate_indicators"]

# ❌ WRONG: Mixed responsibilities
class MarketDataServer(BaseMCPService):
    """Handles market data, news, and fraud detection"""  # Too broad
    tools = ["get_stock_prices", "analyze_news_sentiment", "detect_fraud"]
```

### 2. **Generalization Standards**

#### 2.1 Generic Interfaces
- **Rule**: Use generic interfaces that work across different data sources
- **Enforcement**:
  - Abstract base classes for common patterns
  - Configuration-driven behavior
  - Avoid hardcoded data source specifics
- **Example**:
```python
# ✅ CORRECT: Generic interface
class BaseDataClient(ABC):
    @abstractmethod
    async def search(self, query: str, **kwargs) -> Dict[str, Any]:
        pass

class GovInfoClient(BaseDataClient):
    async def search(self, query: str, collection: str = "BILLS", **kwargs):
        # Implementation

# ❌ WRONG: Hardcoded specifics
class GovInfoClient:
    async def search_bills(self, query: str):  # Too specific
        # Implementation
```

#### 2.2 Configuration-Driven Design
- **Rule**: Behavior should be controlled by configuration, not hardcoded
- **Enforcement**:
  - All URLs, timeouts, retry counts should be configurable
  - Feature flags for optional functionality
  - Environment-specific configurations
- **Example**:
```python
# ✅ CORRECT: Configuration-driven
class MCPConfig:
    api_base_url: str
    timeout: int = 30
    retry_attempts: int = 3
    enable_caching: bool = True

# ❌ WRONG: Hardcoded values
class DataClient:
    API_BASE_URL = "https://api.example.com"  # Should be configurable
    TIMEOUT = 30  # Should be configurable
```

### 3. **Portability Standards**

#### 3.1 Container-Ready Code
- **Rule**: All code must be container-ready with minimal external dependencies
- **Enforcement**:
  - Use environment variables for configuration
  - Minimal system dependencies
  - Cross-platform compatibility
- **Example**:
```python
# ✅ CORRECT: Container-ready
import os
from dotenv import load_dotenv

load_dotenv()  # Load from environment or .env file
api_key = os.getenv("API_KEY")

# ❌ WRONG: System-dependent
import sys
if sys.platform == "win32":  # Avoid platform-specific code
    # Windows-specific implementation
```

#### 3.2 Environment Agnostic
- **Rule**: Code should work in any environment (dev, staging, prod)
- **Enforcement**:
  - No hardcoded paths
  - No environment-specific assumptions
  - Graceful handling of missing dependencies
- **Example**:
```python
# ✅ CORRECT: Environment agnostic
def get_database_url():
    return os.getenv("DATABASE_URL", "sqlite:///default.db")

# ❌ WRONG: Environment assumptions
def get_database_url():
    return "postgresql://localhost:5432/prod_db"  # Assumes specific setup
```

### 4. **Scalability Standards**

#### 4.1 Stateless Design
- **Rule**: Servers must be stateless to support horizontal scaling
- **Enforcement**:
  - No instance variables storing request-specific data
  - Use external storage for state (Redis, database)
  - Session data must be externalized
- **Example**:
```python
# ✅ CORRECT: Stateless design
class MarketDataServer(BaseMCPService):
    def __init__(self, config: MCPConfig):
        self.config = config
        self.cache = RedisCache()  # External state storage
    
    async def get_stock_prices(self, ticker: str):
        # Use external cache, not instance variables
        cached = await self.cache.get(f"prices:{ticker}")
        if cached:
            return cached

# ❌ WRONG: Stateful design
class MarketDataServer(BaseMCPService):
    def __init__(self, config: MCPConfig):
        self.config = config
        self._price_cache = {}  # Instance state - not scalable
    
    async def get_stock_prices(self, ticker: str):
        if ticker in self._price_cache:  # Instance state
            return self._price_cache[ticker]
```

#### 4.2 Resource Efficiency
- **Rule**: Optimize for both horizontal and vertical scaling
- **Enforcement**:
  - Connection pooling for databases/APIs
  - Memory-efficient data structures
  - Async/await for I/O operations
  - Proper cleanup of resources
- **Example**:
```python
# ✅ CORRECT: Resource efficient
import aiohttp
from contextlib import asynccontextmanager

class APIClient:
    def __init__(self):
        self.session = None
    
    @asynccontextmanager
    async def get_session(self):
        if not self.session:
            self.session = aiohttp.ClientSession()
        try:
            yield self.session
        finally:
            await self.session.close()

# ❌ WRONG: Resource inefficient
class APIClient:
    async def make_request(self, url: str):
        session = aiohttp.ClientSession()  # New session every time
        response = await session.get(url)
        await session.close()  # Manual cleanup
        return response
```

### 5. **Interchangeability Standards**

#### 5.1 Standardized Interfaces
- **Rule**: Use standardized interfaces for server replacement
- **Enforcement**:
  - All servers implement BaseMCPService
  - Consistent method signatures
  - Standard error handling
- **Example**:
```python
# ✅ CORRECT: Standardized interface
class BaseMCPService(ABC):
    @abstractmethod
    async def get_capabilities(self) -> ServerCapabilities: pass
    
    @abstractmethod
    async def health_check(self) -> ServerHealth: pass
    
    @abstractmethod
    async def start(self) -> bool: pass

class GovInfoServer(BaseMCPService):
    async def get_capabilities(self) -> ServerCapabilities:
        return ServerCapabilities(
            name="govinfo",
            version="1.0.0",
            description="Government publications server",
            tools=["search_govinfo", "get_bill_details"],
            dependencies=[],
            config_schema={}
        )

# ❌ WRONG: Inconsistent interfaces
class GovInfoServer:
    async def get_server_info(self):  # Different method name
        return {"name": "govinfo", "version": "1.0.0"}
    
    def check_health(self):  # Different method signature
        return "healthy"
```

#### 5.2 Plugin Architecture
- **Rule**: Support plugin architecture for swapping implementations
- **Enforcement**:
  - Factory patterns for server creation
  - Dependency injection for services
  - Configuration-driven server selection
- **Example**:
```python
# ✅ CORRECT: Plugin architecture
class ServerFactory:
    @staticmethod
    def create_server(server_type: str, config: Dict[str, Any]) -> BaseMCPService:
        if server_type == "govinfo":
            return GovInfoServer(MCPConfig(**config))
        elif server_type == "sec_edgar":
            return SECServer(MCPConfig(**config))
        else:
            raise ValueError(f"Unknown server type: {server_type}")

# ❌ WRONG: Hardcoded server selection
def get_server():
    return GovInfoServer()  # No flexibility
```

### 6. **Performance Standards**

#### 6.1 Caching Strategies
- **Rule**: Implement proper caching for performance
- **Enforcement**:
  - Cache frequently accessed data
  - Use appropriate cache TTL
  - Cache invalidation strategies
- **Example**:
```python
# ✅ CORRECT: Proper caching
class DataProcessor:
    def __init__(self):
        self.cache = CacheManager()
        self.cache.register_strategy("memory", InMemoryCache(), is_default=True)
    
    async def process_data(self, query: str):
        cached = await self.cache.get(f"data:{query}")
        if cached:
            return cached
        
        result = await self.expensive_operation(query)
        await self.cache.set(f"data:{query}", result, ttl=3600)
        return result

# ❌ WRONG: No caching
class DataProcessor:
    async def process_data(self, query: str):
        return await self.expensive_operation(query)  # Always expensive
```

#### 6.2 Rate Limiting & Throttling
- **Rule**: Implement rate limiting to prevent abuse
- **Enforcement**:
  - Respect API rate limits
  - Implement client-side throttling
  - Graceful degradation under load
- **Example**:
```python
# ✅ CORRECT: Rate limiting
import time
from collections import deque

class RateLimiter:
    def __init__(self, max_calls: int, time_window: int):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = deque()
    
    async def acquire(self):
        now = time.time()
        # Remove old calls outside time window
        while self.calls and self.calls[0] <= now - self.time_window:
            self.calls.popleft()
        
        if len(self.calls) >= self.max_calls:
            # Wait until we can make another call
            wait_time = self.time_window - (now - self.calls[0])
            await asyncio.sleep(wait_time)
        
        self.calls.append(now)

# ❌ WRONG: No rate limiting
class APIClient:
    async def make_request(self, url: str):
        # No rate limiting - could get blocked
        return await self.session.get(url)
```

### 7. **Error Handling Standards**

#### 7.1 Standardized Error Responses
- **Rule**: Use standardized error responses across all servers
- **Enforcement**:
  - Consistent error structure
  - Proper error classification
  - Retryable vs non-retryable errors
- **Example**:
```python
# ✅ CORRECT: Standardized errors
@dataclass
class MCPErrors:
    error_type: ErrorType
    message: str
    details: Optional[Dict[str, Any]] = None
    retryable: bool = False
    suggested_action: Optional[str] = None

class ErrorHandler:
    async def handle_error(self, error: Exception) -> MCPErrors:
        error_type = self._classify_error(error)
        return MCPErrors(
            error_type=error_type,
            message=str(error),
            retryable=self._is_retryable(error)
        )

# ❌ WRONG: Inconsistent errors
class ErrorHandler:
    def handle_error(self, error: Exception):
        if isinstance(error, ValueError):
            return {"error": "validation_failed", "message": str(error)}
        elif isinstance(error, ConnectionError):
            return {"error": "connection_failed", "message": str(error), "retry": True}
        else:
            return str(error)  # Inconsistent format
```

#### 7.2 Graceful Degradation
- **Rule**: Services should degrade gracefully when dependencies fail
- **Enforcement**:
  - Circuit breaker patterns
  - Fallback mechanisms
  - Partial functionality when possible
- **Example**:
```python
# ✅ CORRECT: Graceful degradation
class CompositeService:
    def __init__(self):
        self.primary_service = PrimaryService()
        self.fallback_service = FallbackService()
    
    async def get_data(self, query: str):
        try:
            return await self.primary_service.get_data(query)
        except ServiceUnavailableError:
            # Fall back to secondary service
            return await self.fallback_service.get_data(query)

# ❌ WRONG: No fallback
class CompositeService:
    def __init__(self):
        self.primary_service = PrimaryService()
    
    async def get_data(self, query: str):
        return await self.primary_service.get_data(query)  # Fails if primary is down
```

### 8. **Security Standards**

#### 8.1 Input Validation
- **Rule**: Validate all inputs to prevent injection attacks
- **Enforcement**:
  - Schema validation for all inputs
  - Sanitize user inputs
  - Type checking and bounds checking
- **Example**:
```python
# ✅ CORRECT: Input validation
from pydantic import BaseModel, Field, validator

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    limit: int = Field(10, ge=1, le=100)
    offset: int = Field(0, ge=0)
    
    @validator('query')
    def validate_query(cls, v):
        if not v.strip():
            raise ValueError('Query cannot be empty')
        return v.strip()

# ❌ WRONG: No validation
class SearchRequest:
    def __init__(self, query, limit=10, offset=0):
        self.query = query  # No validation
        self.limit = limit
        self.offset = offset
```

#### 8.2 Authentication & Authorization
- **Rule**: Implement proper authentication and authorization
- **Enforcement**:
  - API key validation
  - Role-based access control
  - Secure credential storage
- **Example**:
```python
# ✅ CORRECT: Proper auth
class AuthMiddleware:
    async def authenticate(self, request: Request) -> Optional[User]:
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            raise AuthenticationError("API key required")
        
        user = await self.validate_api_key(api_key)
        if not user:
            raise AuthenticationError("Invalid API key")
        
        return user

# ❌ WRONG: No auth
class AuthMiddleware:
    async def authenticate(self, request: Request) -> Optional[User]:
        return None  # No authentication
```

## Code Review Checklist

### Before Submitting Code

#### ✅ **Modularity**
- [ ] Server is independently deployable
- [ ] No hard dependencies on other servers
- [ ] Single responsibility principle followed
- [ ] Clear separation of concerns

#### ✅ **Generalization**
- [ ] Generic interfaces implemented
- [ ] Configuration-driven behavior
- [ ] Abstract base classes used where appropriate
- [ ] Extensible design patterns

#### ✅ **Portability**
- [ ] Container-ready implementation
- [ ] Environment-agnostic configuration
- [ ] Cross-platform compatibility
- [ ] Minimal external dependencies

#### ✅ **Scalability**
- [ ] Stateless design implemented
- [ ] Resource-efficient code
- [ ] Async/await used for I/O
- [ ] Connection pooling implemented

#### ✅ **Interchangeability**
- [ ] Standardized interfaces
- [ ] Plugin architecture support
- [ ] Backward compatibility maintained
- [ ] Graceful degradation

#### ✅ **Performance**
- [ ] Proper caching strategies
- [ ] Rate limiting implemented
- [ ] Memory-efficient data structures
- [ ] Performance monitoring

#### ✅ **Security**
- [ ] Input validation implemented
- [ ] Authentication/authorization
- [ ] Secure credential handling
- [ ] Error information doesn't leak secrets

#### ✅ **Testing**
- [ ] Unit tests for all components
- [ ] Integration tests for server interactions
- [ ] Performance tests for scalability
- [ ] Security tests for vulnerabilities

## Automated Enforcement

### Cline Configuration Rules

Add these rules to Cline's configuration to automatically enforce MCP standards:

```yaml
# .cline/rules.yml
rules:
  mcp_modularity:
    description: "Enforce MCP modularity standards"
    patterns:
      - "no-hard-dependencies-between-servers"
      - "single-responsibility-principle"
      - "independent-deployment-ready"
  
  mcp_generalization:
    description: "Enforce MCP generalization standards"
    patterns:
      - "abstract-base-classes-required"
      - "configuration-driven-behavior"
      - "generic-interfaces-only"
  
  mcp_scalability:
    description: "Enforce MCP scalability standards"
    patterns:
      - "stateless-design-required"
      - "async-await-for-io"
      - "connection-pooling-implemented"
  
  mcp_security:
    description: "Enforce MCP security standards"
    patterns:
      - "input-validation-required"
      - "authentication-middleware"
      - "secure-error-handling"
```

This comprehensive set of standards ensures that all MCP servers in the GovAnalysis platform are modular, scalable, portable, and follow industry best practices for microservice architecture.