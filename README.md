# PHP mail packages on Packagist (December 2026)

Every Packagist package returned by the search API for six terms (mail, email, mailer, smtp, newsletter, bulk-mail; as keywords and as tags), read on 2026-12-20: **1,827 packages**.

Write-up: [Best PHP Email Library in 2026: We Checked 1,827 Mail Packages on Packagist](https://scriptxeno.github.io/posts/best-php-email-library/) (ScriptXeno).

## Files

- `data/packages.tsv`: one row per package. Columns: name, downloads_total, downloads_monthly, stars, abandoned (1 = marked abandoned on Packagist), licence, repository, latest (latest stable version), latest_date, releases_12m, php_min (PHP requirement of the latest release), advisories (security advisories on record, all versions), smtp/dkim/queue/api (1 if the description or keywords mention it; a lower bound), keywords.
- `data/summary.txt`: the group figures used in the post.
- `collect/php_mail.py`: the collector (Python stdlib only; Packagist search, package and p2 metadata, security-advisories API; one request every 0.5 s).
- `check/handcheck.py`, `check/handcheck.txt`: 30 rows (top 20 by downloads + 10 random) compared with live Packagist on 2026-12-22. 30/30 matched on abandoned flag and latest version; download counts had only grown.

## Limits

The set depends on Packagist search, so some mail-related packages are missing (for example resend/resend-php and wildbit/postmark-php). "advisories" counts every advisory ever published, fixed or not. GitHub archived status was not read.

## Licence

Code MIT. Data CC BY 4.0: cite "ScriptXeno, PHP mail packages on Packagist, December 2026" and link the post. The underlying metadata comes from [Packagist](https://packagist.org).
