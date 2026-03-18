# twapi - CLI for TwitterAPI.io

Command-line interface for interacting with Twitter/X via [TwitterAPI.io](https://twitterapi.io).

## Installation

```bash
pip install cli-anything-twapi
```

## Quick Start

```bash
# Set your API key
twapi config set api_key YOUR_API_KEY

# Or use environment variable
export TWAPI_API_KEY=your_key

# Get user info
twapi user info elonmusk

# Search tweets
twapi search "AI from:elonmusk"

# Get trending topics
twapi trends

# For write operations, login first
twapi login
twapi tweet create "Hello from twapi!"
```

## JSON Mode

Add `--json` for machine-readable output:

```bash
twapi --json user info elonmusk
twapi --json search "bitcoin" --type Top
```

## All Commands

Run `twapi --help` for the full command list, or `twapi <command> --help` for details on any command.

| Group | Commands |
|-------|----------|
| `user` | info, about, followers, following, verified-followers, tweets, timeline, mentions, search, relationship, batch, follow, unfollow |
| `tweet` | get, replies, replies-v2, quotes, retweeters, thread, create, delete, like, unlike, retweet |
| `search` | Advanced tweet search with filters |
| `trends` | Trending topics by location |
| `dm` | Send direct messages |
| `upload` | Upload media files |
| `profile` | update, avatar, banner |
| `webhook` | list, add, activate, deactivate, delete |
| `monitor` | list, add, remove |
| `community` | info, tweets, members, moderators, search, create, delete, join, leave |
| `list` | followers, members, timeline |
| `account` | Check credits |
| `article` | Get Twitter articles |
| `space` | Get Space details |
| `config` | set, get |
| `login` | Interactive login for write ops |

## Configuration

Config is stored at `~/.config/twapi/config.json`. Environment variables take precedence:

- `TWAPI_API_KEY` - API key
- `TWAPI_LOGIN_COOKIE` - Login cookie for write operations
- `TWAPI_PROXY` - Proxy for write operations
