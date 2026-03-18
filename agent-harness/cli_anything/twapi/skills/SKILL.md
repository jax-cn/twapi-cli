---
name: twapi
version: 0.1.0
description: CLI for TwitterAPI.io - read/write Twitter/X data via API
install: pip install cli-anything-twapi
binary: twapi
auth:
  - type: api-key
    env: TWAPI_API_KEY
    header: x-api-key
    setup: "twapi config set api_key YOUR_KEY"
  - type: login-cookie
    env: TWAPI_LOGIN_COOKIE
    setup: "twapi login"
    note: "Required for write operations (tweet, like, follow, DM, etc.)"
tags: [twitter, x, social-media, api, tweets, users]
---

# twapi CLI

Command-line interface for [TwitterAPI.io](https://twitterapi.io). Read tweets, user profiles, trends, and perform write actions (post, like, follow, DM) from the terminal.

## Setup

```bash
pip install cli-anything-twapi
twapi config set api_key YOUR_API_KEY
```

For write operations (tweet, like, follow, DM):
```bash
twapi login  # interactive, saves cookie
```

## Global Options

| Flag | Description |
|------|-------------|
| `--json` | Output raw JSON (for piping/agent use) |
| `--api-key KEY` | Override API key |
| `--cookie COOKIE` | Override login cookie |
| `--proxy PROXY` | Override proxy |

## Command Groups

### user - User operations
```bash
twapi user info <username>              # Get profile info
twapi user about <username>             # Get about/profile details
twapi user followers <username>         # List followers (paginated)
twapi user following <username>         # List followings
twapi user verified-followers <user_id> # Verified followers only
twapi user tweets <username>            # Recent tweets
twapi user timeline <user_id>           # Timeline by user ID
twapi user mentions <username>          # Tweets mentioning user
twapi user search <query>               # Search users by keyword
twapi user relationship <source> <target> # Check follow relationship
twapi user batch <id1,id2,...>          # Batch lookup by IDs
twapi user follow <user_id>             # Follow (requires cookie)
twapi user unfollow <user_id>           # Unfollow (requires cookie)
```

### tweet - Tweet operations
```bash
twapi tweet get <id1,id2,...>           # Get tweets by IDs
twapi tweet replies <tweet_id>          # Get replies
twapi tweet replies-v2 <tweet_id> --sort Likes  # Sorted replies
twapi tweet quotes <tweet_id>           # Get quote tweets
twapi tweet retweeters <tweet_id>       # Get retweeters
twapi tweet thread <tweet_id>           # Full thread context
twapi tweet create "Hello world!"       # Post a tweet
twapi tweet create "reply" --reply-to <id>  # Reply
twapi tweet delete <tweet_id>           # Delete a tweet
twapi tweet like <tweet_id>             # Like
twapi tweet unlike <tweet_id>           # Unlike
twapi tweet retweet <tweet_id>          # Retweet
```

### search - Advanced tweet search
```bash
twapi search "AI from:elonmusk"         # Search tweets
twapi search "#bitcoin min_faves:100" --type Top
twapi search "query" --cursor <cursor>  # Paginate
```

### trends
```bash
twapi trends                            # Worldwide trends
twapi trends --woeid 23424977           # US trends
```

### dm - Direct messages
```bash
twapi dm <user_id> "Hello!"            # Send DM
```

### upload - Media
```bash
twapi upload photo.jpg                  # Upload, returns media_id
twapi tweet create "pic" --media <media_id>  # Tweet with media
```

### profile - Profile management
```bash
twapi profile update --name "New Name" --bio "New bio"
twapi profile avatar photo.jpg
twapi profile banner banner.jpg
```

### webhook - Filter rules
```bash
twapi webhook list                      # List all rules
twapi webhook add "my-rule" "from:user" --interval 100
twapi webhook activate <rule_id> <tag> <value>
twapi webhook delete <rule_id>
```

### monitor - User tweet monitoring
```bash
twapi monitor list                      # List monitored users
twapi monitor add <username>            # Start monitoring
twapi monitor remove <id_for_user>      # Stop monitoring
```

### community
```bash
twapi community info <id>               # Community details
twapi community tweets <id>             # Community tweets
twapi community members <id>            # Members
twapi community moderators <id>         # Moderators
twapi community search "query"          # Search across communities
twapi community create "Name" "Desc"    # Create (requires cookie)
twapi community join <id>               # Join
twapi community leave <id>              # Leave
twapi community delete <id> <name>      # Delete
```

### list - Twitter Lists
```bash
twapi list followers <list_id>
twapi list members <list_id>
twapi list timeline <list_id>
```

### Other commands
```bash
twapi account                           # Check credits/balance
twapi article <tweet_id>                # Get Twitter article
twapi space <space_id>                  # Get Space details
twapi login                             # Interactive login
twapi config set <key> <value>          # Set config
twapi config get [key]                  # Show config
```

## Pagination

Most list commands support `--cursor`. Use the cursor printed at the end of results:
```bash
twapi user followers elonmusk --cursor "abc123..."
```

For JSON mode, `next_cursor` and `has_next_page` are in the response.

## Agent Usage

Use `--json` for structured output. All commands return consistent JSON:
```bash
twapi --json user info elonmusk | jq '.data.followers'
twapi --json search "AI" | jq '.tweets[].text'
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `TWAPI_API_KEY` | API key (overrides config) |
| `TWAPI_LOGIN_COOKIE` | Login cookie (overrides config) |
| `TWAPI_PROXY` | Proxy URL (overrides config) |
