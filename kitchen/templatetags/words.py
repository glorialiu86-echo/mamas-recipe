from django import template
from django.utils.translation import get_language
from django_countries import countries
register = template.Library()

@register.simple_tag
def say(zh,en):
    return zh if (get_language() or '').startswith('zh') else en

@register.filter
def country(code):
    return dict(countries).get(code,'')
