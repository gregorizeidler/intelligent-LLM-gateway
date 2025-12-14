# Helm Chart for Intelligent LLM Gateway

## Installation

```bash
# Install chart
helm install llm-gateway ./helm

# Install with custom values
helm install llm-gateway ./helm -f my-values.yaml

# Upgrade
helm upgrade llm-gateway ./helm

# Uninstall
helm uninstall llm-gateway
```

## Configuration

Edit `values.yaml` to configure:
- Replica count
- Resource limits
- Environment variables (API keys)
- Ingress settings
- Autoscaling

## Requirements

- Kubernetes 1.19+
- Helm 3.0+
- Redis (for caching)
- Qdrant (for vector search)

## Values

See `values.yaml` for all configurable options.

