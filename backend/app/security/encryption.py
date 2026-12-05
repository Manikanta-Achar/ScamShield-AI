"""Storage boundary: never persist raw input. MongoDB Atlas provides encryption at rest;
transport uses TLS. No unaudited application encryption or hardcoded encryption keys are used.
Deployments requiring field-level encryption must configure MongoDB CSFLE separately.
"""
