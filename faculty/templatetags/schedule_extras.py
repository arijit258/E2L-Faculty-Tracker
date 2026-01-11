from django import template

register = template.Library()


@register.filter
def dictgetitem(dictionary, key):
    """
    Template filter to access dictionary values by key.
    Usage: {{ schedule_by_day|dictgetitem:day_num }}
    """
    if dictionary is None:
        return []
    try:
        return dictionary.get(key, [])
    except (TypeError, AttributeError):
        return []
