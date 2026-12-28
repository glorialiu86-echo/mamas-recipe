from django import template

from kitchen.cover_cache import dimensions

register = template.Library()


@register.simple_tag
def comic_size(page, thumb=False):
    if not page or not page.portrait_id:
        return None
    photo = page.portrait
    part = "warm" if page.warm and "warm" in photo.sizes else "base"
    return dimensions(photo, "thumb" if thumb else part)
