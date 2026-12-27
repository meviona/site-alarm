# site-alarm
Opens a few pages every 5 minutes and sends a mail when one fails twice in a row, a minute apart.
Secrets: `PAGES` (one per line, `address` or `address=text it must hold`), `MAIL_TO` (separated by spaces), `MAIL_FROM`, `SENDGRID_KEY` (Mail Send permission only).
Test: Actions, check, Run workflow, with "fake" ticked. One mail titled "[TEST] Site alarm works" must arrive.
