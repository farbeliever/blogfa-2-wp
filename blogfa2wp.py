#!/usr/bin/env python3
"""blogfa2wp: convert a Blogfa HTML template into an installable WordPress theme.

Usage:
    python blogfa2wp.py template.html --name "My Theme" --out output

Only the Python standard library is used.
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

__version__ = "0.1.0"

# Blogfa-style tag -> WordPress PHP. Edit here or pass your own with --map.
SITE_TAGS = {
    "BlogTitle": "<?php bloginfo('name'); ?>",
    "BlogDescription": "<?php bloginfo('description'); ?>",
    "BlogUrl": "<?php echo esc_url(home_url('/')); ?>",
}
POST_TAGS = {
    "PostTitle": "<?php the_title(); ?>",
    "PostBody": "<?php the_content(); ?>",
    "PostContent": "<?php the_content(); ?>",
    "PostDate": "<?php echo esc_html(get_the_date()); ?>",
    "PostLink": "<?php the_permalink(); ?>",
    "PostAuthor": "<?php the_author(); ?>",
    "PostCategory": "<?php the_category(', '); ?>",
    "PostCommentCount": "<?php echo (int) get_comments_number(); ?>",
}

DEFAULT_LOOP = (
    '<article id="post-<?php the_ID(); ?>" <?php post_class(); ?>>\n'
    '  <h2><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2>\n'
    '  <div class="entry"><?php the_content(); ?></div>\n'
    '</article>'
)

POSTS_BLOCK_RE = re.compile(r"<(Posts?)\s*>(.*?)</\1\s*>", re.I | re.S)
STYLE_RE = re.compile(r"<style[^>]*>(.*?)</style>", re.I | re.S)
LINK_RE = re.compile(r"<link\b[^>]*>", re.I)


def read_text(path):
    data = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp1256"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def apply_tags(text, mapping):
    """Replace <Tag>, <$Tag$>, {Tag} and <!--Tag--> with PHP code."""
    for name, php in mapping.items():
        pattern = re.compile(
            r"<\$?%s\$?\s*/?>|\{\$?%s\$?\}|<!--\s*%s\s*-->" % ((re.escape(name),) * 3),
            re.I,
        )
        text = pattern.sub(lambda _m, p=php: p, text)
    return text


def extract_css(html, base_dir, warnings):
    """Pull inline <style> blocks and local stylesheet links out of the HTML."""
    chunks = []

    def style_sub(m):
        chunks.append(m.group(1).strip())
        return ""

    def link_sub(m):
        tag = m.group(0)
        if not re.search(r"rel\s*=\s*[\"']?stylesheet", tag, re.I):
            return tag
        h = re.search(r"href\s*=\s*[\"']([^\"']+)[\"']", tag, re.I)
        if not h or re.match(r"(https?:)?//", h.group(1)):
            return tag  # external stylesheet stays as is
        path = base_dir / h.group(1).split("?")[0]
        if path.is_file():
            chunks.append(read_text(path).strip())
            return ""
        warnings.append("stylesheet not found: %s" % h.group(1))
        return tag

    html = STYLE_RE.sub(style_sub, html)
    html = LINK_RE.sub(link_sub, html)
    return html, chunks


def prepare_document(html):
    """Make the HTML skeleton WordPress-aware (head, body, footer hooks)."""
    if not (re.search(r"<head\b", html, re.I) and re.search(r"<body\b", html, re.I)):
        raise ValueError("template must contain <head> and <body>")
    html = re.sub(r"<title[^>]*>.*?</title>", "", html, flags=re.I | re.S)
    html = re.sub(r"<meta[^>]+(charset|viewport)[^>]*>", "", html, flags=re.I)
    html = re.sub(r"<html\b[^>]*>", lambda _m: "<html <?php language_attributes(); ?>>",
                  html, count=1, flags=re.I)
    head_open = ("<head>\n<meta charset=\"<?php bloginfo('charset'); ?>\">\n"
                 "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">")
    html = re.sub(r"<head\b[^>]*>", lambda _m: head_open, html, count=1, flags=re.I)
    html = re.sub(r"</head\s*>", lambda _m: "<?php wp_head(); ?>\n</head>",
                  html, count=1, flags=re.I)
    html = re.sub(r"<body\b[^>]*>",
                  lambda _m: "<body <?php body_class(); ?>>\n<?php wp_body_open(); ?>",
                  html, count=1, flags=re.I)
    html = re.sub(r"</body\s*>", lambda _m: "<?php wp_footer(); ?>\n</body>",
                  html, count=1, flags=re.I)
    return html


def split_template(html, warnings):
    """Return (header_part, loop_part, footer_part)."""
    m = POSTS_BLOCK_RE.search(html)
    if m:
        return html[:m.start()], m.group(2), html[m.end():]
    warnings.append("no <Posts> block found; using a default post layout "
                    "and keeping the whole page in header.php")
    idx = re.search(r"<\?php wp_footer\(\); \?>", html).start()
    return html[:idx], DEFAULT_LOOP, html[idx:]


def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "blogfa-theme"


def build_functions_php(slug):
    fn = "b2w_" + slug.replace("-", "_")
    return """<?php
if (!defined('ABSPATH')) {
    exit;
}

function __FN___setup() {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    add_theme_support('automatic-feed-links');
    add_theme_support('html5', array('search-form', 'comment-form', 'comment-list', 'gallery', 'caption'));
    register_nav_menus(array('primary' => 'Primary Menu'));
}
add_action('after_setup_theme', '__FN___setup');

function __FN___assets() {
    wp_enqueue_style('__SLUG__-style', get_stylesheet_uri(), array(), wp_get_theme()->get('Version'));
}
add_action('wp_enqueue_scripts', '__FN___assets');
""".replace("__FN__", fn).replace("__SLUG__", slug)


def build_index_php():
    return """<?php get_header(); ?>
<?php if (have_posts()) : while (have_posts()) : the_post(); ?>
%s
<?php endwhile; the_posts_pagination(); else : ?>
<p>No posts found.</p>
<?php endif; ?>
<?php get_footer(); ?>
"""


def convert(template_path, name, author="", extra_css=(), out_dir="output",
            custom_map=None):
    """Convert a template. Returns (theme_dir, zip_path, warnings)."""
    warnings = []
    template_path = Path(template_path)
    site_tags, post_tags = dict(SITE_TAGS), dict(POST_TAGS)
    if custom_map:
        site_tags.update(custom_map.get("site", {}))
        post_tags.update(custom_map.get("post", {}))

    html = read_text(template_path)
    html, css_chunks = extract_css(html, template_path.parent, warnings)
    for css_file in extra_css:
        css_chunks.append(read_text(css_file).strip())
    html = prepare_document(html)
    header, loop, footer = split_template(html, warnings)

    header = apply_tags(header, site_tags)
    footer = apply_tags(footer, site_tags)
    loop = apply_tags(apply_tags(loop, post_tags), site_tags)

    slug = slugify(name)
    theme_dir = Path(out_dir) / slug
    theme_dir.mkdir(parents=True, exist_ok=True)

    style_header = (
        "/*\nTheme Name: %s\nAuthor: %s\nDescription: Converted from a Blogfa "
        "template with blogfa2wp.\nVersion: 1.0.0\nText Domain: %s\n*/\n\n"
        % (name, author or "Unknown", slug)
    )
    files = {
        "style.css": style_header + "\n\n".join(css_chunks) + "\n",
        "functions.php": build_functions_php(slug),
        "header.php": header,
        "index.php": build_index_php() % loop,
        "footer.php": footer,
    }
    for fname, content in files.items():
        (theme_dir / fname).write_text(content, encoding="utf-8")

    zip_path = Path(out_dir) / (slug + ".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in files:
            zf.write(theme_dir / fname, "%s/%s" % (slug, fname))
    return theme_dir, zip_path, warnings


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Convert a Blogfa HTML template to a WordPress theme zip.")
    p.add_argument("template", help="path to the Blogfa template (.html)")
    p.add_argument("--name", required=True, help="theme name")
    p.add_argument("--author", default="", help="theme author")
    p.add_argument("--css", action="append", default=[],
                   help="extra CSS file to append (can repeat)")
    p.add_argument("--out", default="output", help="output folder")
    p.add_argument("--map", help="JSON file with custom tag mappings")
    p.add_argument("--version", action="version", version=__version__)
    args = p.parse_args(argv)

    custom = None
    if args.map:
        custom = json.loads(read_text(args.map))
    try:
        theme_dir, zip_path, warnings = convert(
            args.template, args.name, args.author, args.css, args.out, custom)
    except (OSError, ValueError) as exc:
        print("Error: %s" % exc, file=sys.stderr)
        return 1
    for w in warnings:
        print("Warning: %s" % w, file=sys.stderr)
    print("Theme folder: %s" % theme_dir)
    print("Install zip : %s" % zip_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
