"""
Utility functions for GitHub integration.
Includes token encryption/decryption and OAuth helpers.
"""

import base64
import hashlib
import logging
import secrets
from typing import Optional, Tuple

from cryptography.fernet import Fernet
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

# Cache timeout for OAuth state (5 minutes)
OAUTH_STATE_TIMEOUT = 300


def get_encryption_key() -> bytes:
    """
    Get the encryption key for token encryption.
    Uses the ENCRYPTION_KEY from settings, hashed to 32 bytes for Fernet.
    """
    key = settings.ENCRYPTION_KEY.encode()
    # Hash the key to ensure it's the right length for Fernet (32 bytes, base64 encoded)
    hashed_key = hashlib.sha256(key).digest()
    return base64.urlsafe_b64encode(hashed_key)


def encrypt_token(token: str) -> str:
    """
    Encrypt a GitHub access token for storage.
    
    Args:
        token: The plain text token to encrypt
        
    Returns:
        Base64-encoded encrypted token
    """
    if not token:
        return ''
    
    try:
        fernet = Fernet(get_encryption_key())
        encrypted = fernet.encrypt(token.encode())
        return encrypted.decode()
    except Exception as e:
        logger.error(f"Error encrypting token: {e}")
        raise


def decrypt_token(encrypted_token: str) -> Optional[str]:
    """
    Decrypt a GitHub access token from storage.
    
    Args:
        encrypted_token: The base64-encoded encrypted token
        
    Returns:
        The decrypted token, or None if decryption fails
    """
    if not encrypted_token:
        return None
    
    try:
        fernet = Fernet(get_encryption_key())
        decrypted = fernet.decrypt(encrypted_token.encode())
        return decrypted.decode()
    except Exception as e:
        logger.error(f"Error decrypting token: {e}")
        return None


def generate_oauth_state(user_id: int) -> str:
    """
    Generate a state parameter for OAuth that encodes the user ID.
    Stores the mapping in cache for validation.
    
    Args:
        user_id: The ID of the user initiating OAuth
        
    Returns:
        A random 32-character hex string
    """
    state = secrets.token_hex(16)
    cache_key = f"github_oauth_state:{state}"
    cache.set(cache_key, user_id, OAUTH_STATE_TIMEOUT)
    return state


def validate_oauth_state(callback_state: str) -> Tuple[bool, Optional[int]]:
    """
    Validate OAuth callback state and return the associated user ID.
    
    Args:
        callback_state: The state returned in the callback
        
    Returns:
        Tuple of (is_valid, user_id)
    """
    if not callback_state:
        return False, None
    
    cache_key = f"github_oauth_state:{callback_state}"
    user_id = cache.get(cache_key)
    
    if user_id is None:
        return False, None
    
    # Delete the state after use (one-time use)
    cache.delete(cache_key)
    
    return True, user_id

