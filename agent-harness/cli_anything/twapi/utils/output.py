"""Output formatting utilities."""
import json
import sys
from datetime import datetime


def output_json(data):
    """Print data as formatted JSON."""
    print(json.dumps(data, indent=2, ensure_ascii=False))


def output_text(text):
    """Print plain text."""
    print(text)


def format_number(n):
    """Format large numbers with K/M suffix."""
    if n is None:
        return "0"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def print_user(user, verbose=False):
    """Print a user profile in text format."""
    name = user.get("name", "")
    handle = user.get("userName", "")
    verified = " ✓" if user.get("isBlueVerified") else ""
    followers = format_number(user.get("followers", 0))
    following = format_number(user.get("following", 0))
    print(f"@{handle} ({name}){verified}")
    if verbose:
        desc = user.get("description", "")
        loc = user.get("location", "")
        created = user.get("createdAt", "")
        tweets = format_number(user.get("statusesCount", 0))
        print(f"  Bio: {desc}")
        if loc:
            print(f"  Location: {loc}")
        print(f"  Followers: {followers} | Following: {following} | Tweets: {tweets}")
        print(f"  Created: {created}")
        print(f"  ID: {user.get('id', '')}")
    else:
        print(f"  {followers} followers | {following} following")


def print_user_list(users, verbose=False):
    """Print a list of users."""
    for i, u in enumerate(users):
        if i > 0:
            print()
        print_user(u, verbose=verbose)


def print_tweet(tweet, verbose=False):
    """Print a tweet in text format."""
    author = tweet.get("author", {})
    handle = author.get("userName", "unknown")
    text = tweet.get("text", "")
    tid = tweet.get("id", "")
    created = tweet.get("createdAt", "")
    likes = format_number(tweet.get("likeCount", 0))
    rts = format_number(tweet.get("retweetCount", 0))
    replies = format_number(tweet.get("replyCount", 0))
    views = format_number(tweet.get("viewCount", 0))

    print(f"@{handle} · {created}")
    print(f"  {text}")
    print(f"  ♥ {likes}  ↻ {rts}  💬 {replies}  👁 {views}  [ID: {tid}]")

    if verbose:
        if tweet.get("quoted_tweet"):
            qt = tweet["quoted_tweet"]
            qt_author = qt.get("author", {}).get("userName", "")
            print(f"  ↳ Quote of @{qt_author}: {qt.get('text', '')[:80]}...")
        url = tweet.get("url", "")
        if url:
            print(f"  URL: {url}")


def print_tweet_list(tweets, verbose=False):
    """Print a list of tweets."""
    for i, t in enumerate(tweets):
        if i > 0:
            print("─" * 60)
        print_tweet(t, verbose=verbose)


def print_pagination(data):
    """Print pagination info if present."""
    has_next = data.get("has_next_page", False)
    cursor = data.get("next_cursor", "")
    if has_next and cursor:
        print(f"\n[Next page cursor: {cursor}]")


def handle_output(data, json_mode, formatter=None):
    """Route output to JSON or text formatter."""
    if json_mode:
        output_json(data)
    elif formatter:
        formatter(data)
    else:
        output_json(data)
