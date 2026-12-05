# blogfa2wp

تبدیل قالب‌های HTML بلاگفا به قالب وردپرس (فایل zip قابل نصب).
Convert Blogfa HTML templates into installable WordPress themes.

بدون هیچ وابستگی؛ فقط پایتون ۳.۸ یا بالاتر.

## نصب و اجرا

```bash
git clone https://github.com/farbeliever/blogfa-2-wp.git
cd blogfa-2-wp
python blogfa2wp.py example/sample.html --name "Green Test" --author "YokabedPeymanPour" --out output
```

خروجی:

- `output/green-test/` پوشه‌ی قالب
- `output/green-test.zip` فایل نصبی

در وردپرس: **نمایش ← پوسته‌ها ← افزودن ← بارگذاری پوسته** و فایل zip را انتخاب کنید.

## گزینه‌ها

| گزینه | توضیح |
|---|---|
| `--name` | نام قالب (اجباری) |
| `--author` | نام سازنده |
| `--css فایل.css` | افزودن فایل CSS اضافه (چندبار قابل تکرار) |
| `--out` | پوشه‌ی خروجی (پیش‌فرض `output`) |
| `--map فایل.json` | نگاشت سفارشی تگ‌ها |

## تگ‌های پشتیبانی‌شده

تگ‌ها به شکل‌های `<Tag>`، `<$Tag$>`، `{Tag}` و `<!--Tag-->` شناسایی می‌شوند.

| تگ بلاگفا | معادل وردپرس |
|---|---|
| `BlogTitle` | `bloginfo('name')` |
| `BlogDescription` | `bloginfo('description')` |
| `BlogUrl` | `home_url('/')` |
| `PostTitle` | `the_title()` |
| `PostBody` / `PostContent` | `the_content()` |
| `PostDate` | `get_the_date()` |
| `PostLink` | `the_permalink()` |
| `PostAuthor` | `the_author()` |
| `PostCategory` | `the_category()` |
| `PostCommentCount` | `get_comments_number()` |

بخش بین `<Posts>` و `</Posts>` به حلقه‌ی پست‌های وردپرس تبدیل می‌شود.

### نگاشت سفارشی

تگ‌های هر قالب بلاگفا ممکن است کمی فرق کنند. فایل `map.json`:

```json
{
  "site": {"MyCustomTag": "<?php echo 'hello'; ?>"},
  "post": {"PostSummary": "<?php the_excerpt(); ?>"}
}
```

```bash
python blogfa2wp.py template.html --name "X" --map map.json
```

## کارهایی که انجام می‌شود

- استایل‌های داخل صفحه و فایل‌های CSS محلی در `style.css` جمع می‌شوند
- `wp_head()`، `wp_footer()`، `body_class()` و `language_attributes()` اضافه می‌شوند
- فایل‌های `header.php`، `index.php`، `footer.php`، `functions.php` ساخته می‌شوند
- کدگذاری utf-8 و cp1256 (ویندوز عربی/فارسی) خوانده می‌شود

## محدودیت‌ها

- پوشه‌ی تصاویر قالب خودکار کپی نمی‌شود؛ آدرس تصاویر را دستی اصلاح کنید
- سایدبار، منو و کامنت‌ها فعلاً تبدیل خودکار ندارند
- قبل از استفاده روی سایت اصلی، قالب را روی یک نسخه‌ی تست امتحان کنید

## تست

```bash
python -m unittest discover tests -v
```

## ایده‌های توسعه

- [ ] تبدیل سایدبار به ویجت وردپرس
- [ ] کپی خودکار تصاویر
- [ ] `single.php` و `page.php` جدا
- [ ] پشتیبانی از منو

## لایسنس

MIT
