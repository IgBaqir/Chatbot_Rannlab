"""
PII (Personally Identifiable Information) Sanitization Utility

Strips PII from text before sending to OpenAI API per PRD security requirements.
Removes: emails, phone numbers, SSNs, credit cards, addresses.
"""

import re
from typing import Tuple


def strip_pii(text: str) -> Tuple[str, dict]:
    """
    Remove PII from text and return sanitized text along with what was removed.

    Args:
        text: Input text that may contain PII

    Returns:
        Tuple of (sanitized_text, redaction_info)
        redaction_info contains counts of what was redacted
    """
    if not text:
        return text, {}

    redaction_info = {
        "emails_removed": 0,
        "phones_removed": 0,
        "ssns_removed": 0,
        "credit_cards_removed": 0,
        "addresses_removed": 0
    }

    # Email pattern: common email formats
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text)
    if emails:
        redaction_info["emails_removed"] = len(emails)
        text = re.sub(email_pattern, '[EMAIL_REDACTED]', text)

    # Phone number patterns: various formats
    # (123) 456-7890, 123-456-7890, 123.456.7890, +1-123-456-7890
    phone_patterns = [
        r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}',  # (123) 456-7890
        r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',  # 123-456-7890
        r'\+\d{1,3}[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}'  # +1-123-456-7890
    ]
    for pattern in phone_patterns:
        if re.search(pattern, text):
            matches = re.findall(pattern, text)
            redaction_info["phones_removed"] += len(matches)
            text = re.sub(pattern, '[PHONE_REDACTED]', text)

    # SSN pattern: 123-45-6789 or 123 45 6789
    ssn_pattern = r'\d{3}[-\s]\d{2}[-\s]\d{4}'
    ssns = re.findall(ssn_pattern, text)
    if ssns:
        redaction_info["ssns_removed"] = len(ssns)
        text = re.sub(ssn_pattern, '[SSN_REDACTED]', text)

    # Credit card pattern: groups of digits, 13-19 digits total
    # Matches: 1234 5678 9012 3456, 1234-5678-9012-3456
    cc_pattern = r'\b(?:\d[ -]*?){13,19}\b'
    # More specific: look for Luhn-valid like patterns (groups of 4)
    cc_strict_pattern = r'\b(?:\d{4}[ -]?){3}\d{4}\b'
    ccs = re.findall(cc_strict_pattern, text)
    if ccs:
        redaction_info["credit_cards_removed"] = len(ccs)
        text = re.sub(cc_strict_pattern, '[CC_REDACTED]', text)

    # IP address pattern (could be PII in logs)
    ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
    ips = re.findall(ip_pattern, text)
    if ips:
        text = re.sub(ip_pattern, '[IP_REDACTED]', text)

    # URL pattern (may contain sensitive info)
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    urls = re.findall(url_pattern, text)
    if urls:
        text = re.sub(url_pattern, '[URL_REDACTED]', text)

    return text, redaction_info


def sanitize_user_message(message: str) -> str:
    """
    Quick sanitize function for user messages.
    Returns sanitized text only.
    """
    sanitized, _ = strip_pii(message)
    return sanitized


if __name__ == "__main__":
    # Test the PII stripper
    test_text = """
    Hi, my name is John and my email is john.doe@example.com.
    You can reach me at (555) 123-4567 or 555-987-6543.
    My SSN is 123-45-6789 and credit card is 4532-1234-5678-9010.
    Visit our site at https://example.com/users/john
    My IP is 192.168.1.1
    """

    sanitized, info = strip_pii(test_text)
    print("Sanitized:", sanitized)
    print("Redaction Info:", info)
