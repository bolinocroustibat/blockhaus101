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

# DISABLED (2026-12-27): the tweet jobs no longer work, so they are commented out.
# - send_tweet posts with tweepy's API.update_status and checks the account with verify_credentials:
#   X API v1.1 endpoints, closed to free accounts in 2023. Posting now needs the v2 API
#   (tweepy.Client.create_tweet).
# - The jobs also failed before reaching Twitter: "No DATABASE_URL environment variable set", then
#   Django's system check (base_data_app.AiModel.supplier: CharField without max_length).
# To revive them: fix both, port send_tweet to the v2 API, then uncomment the lines below.

# Le mardi à 14h52
#52 14 * * 2 root . /tmp/cronenv && cd /app && uv run manage.py generate_tweet --type tweets1 >> /proc/1/fd/1 2>&1

# Le vendredi à 14h03
#3 14 * * 5 root . /tmp/cronenv && cd /app && uv run manage.py generate_tweet --type tweets2 >> /proc/1/fd/1 2>&1
CRONTAB

chmod 0644 /etc/cron.d/blockhaus101

exec cron -f
