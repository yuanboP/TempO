"""HTML emission for parsed blocks."""

from docsmith.slugs import slugify


def escape(text):
    """Escape text for inclusion in HTML."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def emit_inline(spans):
    """Emit a span list as inline HTML."""
    parts = []
    for span in spans:
        if span[0] == "text":
            parts.append(escape(span[1]))
        elif span[0] == "strong":
            parts.append("<strong>%s</strong>" % escape(span[1]))
        elif span[0] == "em":
            parts.append("<em>%s</em>" % escape(span[1]))
        elif span[0] == "code":
            parts.append("<code>%s</code>" % escape(span[1]))
        else:
            parts.append('<a href="%s">%s</a>' % (escape(span[2]), escape(span[1])))
    return "".join(parts)


def emit_block(block):
    """Emit one parsed block as HTML."""
    if block.kind == "heading":
        return '<h%d id="%s">%s</h%d>' % (
            block.level, slugify(block.text), emit_inline(block.spans), block.level)
    if block.kind == "code":
        cls = ' class="language-%s"' % block.info if block.info else ""
        return "<pre><code%s>%s</code></pre>" % (cls, escape(block.text))
    if block.kind == "list":
        items = "".join("<li>%s</li>" % emit_inline(item) for item in block.items)
        return "<ul>%s</ul>" % items
    return "<p>%s</p>" % emit_inline(block.spans)
