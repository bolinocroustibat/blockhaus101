#!/bin/bash
set -e

# Save the container env so cron jobs can load it: cron starts jobs with an almost empty env.
# export -p quotes the values and marks them exported, so the commands a job runs see them too.
export -p > /tmp/cronenv

# Create crontab
# Format: min hour dom month dow user command
# dow: 0=Sun, 1=Mon, 2=Tue, 3=Wed, 4=Thu, 5=Fri, 6=Sat
cat > /etc/cron.d/blockhaus101 << 'CRONTAB'
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin

# Every Sunday at 10:00 UTC (the container's time zone, 11:00 in Paris): generate the exhibition
# that opens on Monday at 00:00 Paris time. It does nothing when that week already has one, so
# running it again is harmless.
0 10 * * 0 root . /tmp/cronenv && cd /app && uv run manage.py generate_exhibition --save >> /proc/1/fd/1 2>&1

# DISABLED (2026-12-27): the tweet jobs no longer work, so they are commented out.
# send_tweet posts with tweepy's API.update_status and checks the account with verify_credentials:
# X API v1.1 endpoints, closed to free accounts in 2023. Posting now needs the v2 API
# (tweepy.Client.create_tweet). To revive them, port send_tweet to the v2 API, then uncomment
# the lines below.

# Le mardi à 14h52
#52 14 * * 2 root . /tmp/cronenv && cd /app && uv run manage.py generate_tweet --type tweets1 >> /proc/1/fd/1 2>&1

# Le vendredi à 14h03
#3 14 * * 5 root . /tmp/cronenv && cd /app && uv run manage.py generate_tweet --type tweets2 >> /proc/1/fd/1 2>&1
CRONTAB

chmod 0644 /etc/cron.d/blockhaus101

exec cron -f
