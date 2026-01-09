"""
conftest.py for pytest fixtures.
"""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


User = get_user_model()


@pytest.fixture
def api_client():
    """Return an API client."""
    return APIClient()


@pytest.fixture
def user_factory(db):
    """Factory for creating users."""
    def create_user(email='test@example.com', password='TestPass123', 
                    user_type='developer', **kwargs):
        return User.objects.create_user(
            email=email,
            password=password,
            user_type=user_type,
            **kwargs
        )
    return create_user


@pytest.fixture
def developer_user(user_factory):
    """Create a developer user."""
    return user_factory(email='developer@example.com', user_type='developer')


@pytest.fixture
def company_user(user_factory):
    """Create a company user."""
    return user_factory(email='company@example.com', user_type='company')


@pytest.fixture
def authenticated_client(api_client, developer_user):
    """Return an authenticated API client for developer."""
    refresh = RefreshToken.for_user(developer_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def company_client(api_client, company_user):
    """Return an authenticated API client for company."""
    refresh = RefreshToken.for_user(company_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client
