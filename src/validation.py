"""Input rules shared by feature modules."""
from datetime import date, timedelta
import re
from flask import request


class InvalidInput(Exception):
    def __init__(self, fields):
        self.fields = fields


def body(allowed):
    payload = request.get_json()
    if not isinstance(payload, dict):
        raise InvalidInput({'form': 'Send an object containing the form fields.'})
    if set(payload) - set(allowed):
        raise InvalidInput({'form': 'The request contains unsupported fields.'})
    return payload


def text(value, field, maximum, minimum=0):
    if not isinstance(value, str) or not minimum <= len(value.strip()) <= maximum:
        raise InvalidInput({field: f'Enter {minimum}–{maximum} characters.'})
    return value.strip()


def integer(value, field, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise InvalidInput({field: f'Enter a whole number from 1 to {maximum:,}.'})
    return value


def calendar_date(value, field):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise InvalidInput({field: 'Enter a date as YYYY-MM-DD.'})
    try:
        result = date.fromisoformat(value)
        if not date(1900, 1, 1) <= result <= date(9998, 12, 31):
            raise ValueError
        return result
    except ValueError:
        raise InvalidInput({field: 'Enter a valid date between 1900 and 9998.'}) from None


def monday(value):
    return value - timedelta(days=value.weekday())
