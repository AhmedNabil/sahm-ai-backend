"""Unit tests for sanitization utilities.

Test file: tests/test_sanitization.py
"""

import pytest

from src.utils.sanitization import (
    sanitize_email,
    sanitize_string,
    validate_password_strength,
)


class TestSanitizeString:
    """Tests for string sanitization."""

    def test_sanitize_normal_string(self):
        """Test sanitizing a normal string."""
        result = sanitize_string("  hello world  ")
        assert result == "hello world"

    def test_sanitize_empty_string(self):
        """Test sanitizing an empty string."""
        result = sanitize_string("")
        assert result == ""

    def test_sanitize_none_value(self):
        """Test sanitizing None returns empty string."""
        result = sanitize_string(None)
        assert result == ""

    def test_sanitize_number_to_string(self):
        """Test converting number to string."""
        result = sanitize_string(123)
        assert result == "123"

    def test_sanitize_whitespace_only(self):
        """Test sanitizing whitespace-only string."""
        result = sanitize_string("   \t\n   ")
        assert result == ""

    def test_sanitize_special_characters(self):
        """Test sanitizing string with special characters."""
        result = sanitize_string("  <script>alert('xss')</script>  ")
        assert result == "<script>alert('xss')</script>"


class TestSanitizeEmail:
    """Tests for email sanitization."""

    def test_sanitize_valid_email(self):
        """Test sanitizing a valid email."""
        result = sanitize_email("  User@Example.COM  ")
        assert result == "user@example.com"

    def test_sanitize_email_lowercase(self):
        """Test email is converted to lowercase."""
        result = sanitize_email("UPPERCASE@EXAMPLE.COM")
        assert result == "uppercase@example.com"

    def test_sanitize_invalid_email_format(self):
        """Test invalid email format raises ValueError."""
        with pytest.raises(ValueError):
            sanitize_email("not-an-email")

    def test_sanitize_email_no_domain(self):
        """Test email without domain raises ValueError."""
        with pytest.raises(ValueError):
            sanitize_email("user@")

    def test_sanitize_email_no_at_symbol(self):
        """Test email without @ symbol raises ValueError."""
        with pytest.raises(ValueError):
            sanitize_email("user.example.com")


class TestValidatePasswordStrength:
    """Tests for password strength validation."""

    def test_strong_password_valid(self):
        """Test a strong password passes validation."""
        # Should not raise
        validate_password_strength("StrongPass123!")

    def test_password_too_short(self):
        """Test password shorter than 8 characters fails."""
        with pytest.raises(ValueError):
            validate_password_strength("Short1!")

    def test_password_no_uppercase(self):
        """Test password without uppercase fails."""
        with pytest.raises(ValueError):
            validate_password_strength("lowercase123!")

    def test_password_no_lowercase(self):
        """Test password without lowercase fails."""
        with pytest.raises(ValueError):
            validate_password_strength("UPPERCASE123!")

    def test_password_no_digit(self):
        """Test password without digit fails."""
        with pytest.raises(ValueError):
            validate_password_strength("NoDigits!")

    def test_password_no_special_char(self):
        """Test password without special character fails."""
        with pytest.raises(ValueError):
            validate_password_strength("NoSpecialChar123")

    def test_password_with_spaces(self):
        """Test password with spaces fails."""
        with pytest.raises(ValueError):
            validate_password_strength("Has Space123!")
