"""TwitterAPI.io CLI - Main entry point."""
import shlex
import sys

import click

from cli_anything.twapi.core.client import Client, APIError, blipbird_search
from cli_anything.twapi.core.config import load_config, save_config, get_api_key
from cli_anything.twapi.core.session import Session
from cli_anything.twapi.utils.output import (
    handle_output, output_json, print_user, print_user_list,
    print_tweet, print_tweet_list, print_pagination, format_number,
)

# Global session for tracking write operations
_session = Session()


def get_client(ctx):
    return Client(
        api_key=ctx.obj.get("api_key"),
        login_cookie=ctx.obj.get("login_cookie"),
        proxy=ctx.obj.get("proxy"),
    )


def run(ctx, fn, text_formatter=None):
    """Execute an API call with error handling and output routing."""
    try:
        data = fn()
        if ctx.obj["json"]:
            output_json(data)
        elif text_formatter:
            text_formatter(data)
        else:
            output_json(data)
    except APIError as e:
        if ctx.obj["json"]:
            output_json({"error": e.error_code, "message": e.message})
        else:
            click.echo(f"Error: {e.message}", err=True)
        sys.exit(1)


# ═══════════════════════════════════════════════════════════
#  Root group
# ═══════════════════════════════════════════════════════════

@click.group()
@click.option("--json", "json_mode", is_flag=True, help="Output as JSON")
@click.option("--api-key", envvar="TWAPI_API_KEY", default=None, help="API key")
@click.option("--cookie", envvar="TWAPI_LOGIN_COOKIE", default=None, help="Login cookie for write ops")
@click.option("--proxy", envvar="TWAPI_PROXY", default=None, help="Proxy for write ops")
@click.option("--project", default=None, help="Load a saved project profile")
@click.pass_context
def cli(ctx, json_mode, api_key, cookie, proxy, project):
    """twapi - CLI for TwitterAPI.io

    Interact with Twitter/X via the TwitterAPI.io service.
    Set TWAPI_API_KEY env var or use --api-key, or run: twapi config set api_key YOUR_KEY
    """
    ctx.ensure_object(dict)
    ctx.obj["json"] = json_mode
    ctx.obj["api_key"] = api_key
    ctx.obj["login_cookie"] = cookie
    ctx.obj["proxy"] = proxy
    ctx.obj["session"] = _session

    if project:
        from cli_anything.twapi.core.project import open as open_project
        proj = open_project(project)
        if not ctx.obj["api_key"]:
            ctx.obj["api_key"] = proj.get("api_key")
        if not ctx.obj["login_cookie"]:
            ctx.obj["login_cookie"] = proj.get("login_cookie")
        if not ctx.obj["proxy"]:
            ctx.obj["proxy"] = proj.get("proxy")


# ═══════════════════════════════════════════════════════════
#  config
# ═══════════════════════════════════════════════════════════

@cli.group()
def config():
    """Manage CLI configuration."""
    pass


@config.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key, value):
    """Set a config value (api_key, login_cookie, proxy, default_output)."""
    cfg = load_config()
    if key not in cfg:
        click.echo(f"Unknown key: {key}. Valid: {', '.join(cfg.keys())}", err=True)
        sys.exit(1)
    cfg[key] = value
    save_config(cfg)
    click.echo(f"Set {key} = {'***' if 'key' in key or 'cookie' in key else value}")


@config.command("get")
@click.argument("key", required=False)
@click.pass_context
def config_get(ctx, key):
    """Show config values."""
    cfg = load_config()
    if key:
        val = cfg.get(key, "")
        if "key" in key or "cookie" in key:
            val = val[:8] + "..." if len(val) > 8 else val
        click.echo(f"{key} = {val}")
    else:
        for k, v in cfg.items():
            if "key" in k or "cookie" in k:
                v = v[:8] + "..." if len(v) > 8 else v
            click.echo(f"{k} = {v}")


# ═══════════════════════════════════════════════════════════
#  user
# ═══════════════════════════════════════════════════════════

@cli.group()
def user():
    """User operations - info, followers, tweets, etc."""
    pass


@user.command("info")
@click.argument("username")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_info(ctx, username, verbose):
    """Get user profile info."""
    c = get_client(ctx)

    def fmt(data):
        print_user(data.get("data", {}), verbose=True)

    run(ctx, lambda: c.get_user_info(username), fmt)


@user.command("about")
@click.argument("username")
@click.pass_context
def user_about(ctx, username):
    """Get user about/profile details."""
    c = get_client(ctx)
    run(ctx, lambda: c.get_user_about(username))


@user.command("followers")
@click.argument("username")
@click.option("--cursor", default="", help="Pagination cursor")
@click.option("--page-size", default=200, type=int, help="Results per page (20-200)")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_followers(ctx, username, cursor, page_size, verbose):
    """List user's followers."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("followers", [])
        print_user_list(users, verbose=verbose)
        click.echo(f"\nShowing {len(users)} followers")
        print_pagination(data)

    run(ctx, lambda: c.get_user_followers(username, cursor, page_size), fmt)


@user.command("following")
@click.argument("username")
@click.option("--cursor", default="", help="Pagination cursor")
@click.option("--page-size", default=200, type=int)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_following(ctx, username, cursor, page_size, verbose):
    """List who a user follows."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("followings", [])
        print_user_list(users, verbose=verbose)
        click.echo(f"\nShowing {len(users)} followings")
        print_pagination(data)

    run(ctx, lambda: c.get_user_followings(username, cursor, page_size), fmt)


@user.command("verified-followers")
@click.argument("user_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_verified_followers(ctx, user_id, cursor, verbose):
    """List user's verified followers (by user ID)."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("followers", [])
        print_user_list(users, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_user_verified_followers(user_id, cursor), fmt)


@user.command("tweets")
@click.argument("username")
@click.option("--user-id", default=None, help="Use user ID instead of username")
@click.option("--cursor", default="")
@click.option("--replies/--no-replies", default=False, help="Include replies")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_tweets(ctx, username, user_id, cursor, replies, verbose):
    """Get user's recent tweets."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        click.echo(f"\n{len(tweets)} tweets")
        print_pagination(data)

    run(ctx, lambda: c.get_user_last_tweets(username, user_id, cursor, replies), fmt)


@user.command("timeline")
@click.argument("user_id")
@click.option("--cursor", default="")
@click.option("--replies/--no-replies", default=False)
@click.option("--parent/--no-parent", default=False, help="Include parent tweet for replies")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_timeline(ctx, user_id, cursor, replies, parent, verbose):
    """Get user's timeline (by user ID)."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_user_timeline(user_id, cursor, replies, parent), fmt)


@user.command("mentions")
@click.argument("username")
@click.option("--cursor", default="")
@click.option("--since", "since_time", default=None, type=int, help="Unix timestamp")
@click.option("--until", "until_time", default=None, type=int, help="Unix timestamp")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_mentions(ctx, username, cursor, since_time, until_time, verbose):
    """Get tweets mentioning a user."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_user_mentions(username, cursor, since_time, until_time), fmt)


@user.command("search")
@click.argument("query")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_search(ctx, query, cursor, verbose):
    """Search users by keyword."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("users", [])
        print_user_list(users, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.search_users(query, cursor), fmt)


@user.command("relationship")
@click.argument("source")
@click.argument("target")
@click.pass_context
def user_relationship(ctx, source, target):
    """Check follow relationship between two users."""
    c = get_client(ctx)

    def fmt(data):
        rel = data.get("data", {})
        following = rel.get("following", False)
        followed_by = rel.get("followed_by", False)
        click.echo(f"@{source} → @{target}: {'follows' if following else 'does not follow'}")
        click.echo(f"@{target} → @{source}: {'follows' if followed_by else 'does not follow'}")

    run(ctx, lambda: c.check_follow_relationship(source, target), fmt)


@user.command("batch")
@click.argument("user_ids")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def user_batch(ctx, user_ids, verbose):
    """Get multiple users by IDs (comma-separated)."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("users", [])
        print_user_list(users, verbose=verbose)

    run(ctx, lambda: c.batch_get_users_by_ids(user_ids), fmt)


@user.command("follow")
@click.argument("user_id")
@click.pass_context
def user_follow(ctx, user_id):
    """Follow a user (requires login cookie). Pass user ID."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Followed user {user_id}")

    run(ctx, lambda: c.follow_user(user_id), fmt)


@user.command("unfollow")
@click.argument("user_id")
@click.pass_context
def user_unfollow(ctx, user_id):
    """Unfollow a user (requires login cookie). Pass user ID."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Unfollowed user {user_id}")

    run(ctx, lambda: c.unfollow_user(user_id), fmt)


# ═══════════════════════════════════════════════════════════
#  tweet
# ═══════════════════════════════════════════════════════════

@cli.group()
def tweet():
    """Tweet operations - get, create, like, retweet, etc."""
    pass


@tweet.command("get")
@click.argument("tweet_ids")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def tweet_get(ctx, tweet_ids, verbose):
    """Get tweets by IDs (comma-separated)."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)

    run(ctx, lambda: c.get_tweets_by_ids(tweet_ids), fmt)


@tweet.command("replies")
@click.argument("tweet_id")
@click.option("--cursor", default="")
@click.option("--since", "since_time", default=None, type=int)
@click.option("--until", "until_time", default=None, type=int)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def tweet_replies(ctx, tweet_id, cursor, since_time, until_time, verbose):
    """Get replies to a tweet."""
    c = get_client(ctx)

    def fmt(data):
        replies = data.get("replies", [])
        print_tweet_list(replies, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_tweet_replies(tweet_id, cursor, since_time, until_time), fmt)


@tweet.command("replies-v2")
@click.argument("tweet_id")
@click.option("--cursor", default="")
@click.option("--sort", "query_type", type=click.Choice(["Relevance", "Latest", "Likes"]), default="Relevance")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def tweet_replies_v2(ctx, tweet_id, cursor, query_type, verbose):
    """Get replies to a tweet (v2 with sorting)."""
    c = get_client(ctx)

    def fmt(data):
        replies = data.get("replies", [])
        print_tweet_list(replies, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_tweet_replies_v2(tweet_id, cursor, query_type), fmt)


@tweet.command("quotes")
@click.argument("tweet_id")
@click.option("--cursor", default="")
@click.option("--since", "since_time", default=None, type=int)
@click.option("--until", "until_time", default=None, type=int)
@click.option("--replies/--no-replies", default=True)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def tweet_quotes(ctx, tweet_id, cursor, since_time, until_time, replies, verbose):
    """Get quote tweets of a tweet."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_tweet_quotes(tweet_id, cursor, since_time, until_time, replies), fmt)


@tweet.command("retweeters")
@click.argument("tweet_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def tweet_retweeters(ctx, tweet_id, cursor, verbose):
    """Get users who retweeted a tweet."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("users", [])
        print_user_list(users, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_tweet_retweeters(tweet_id, cursor), fmt)


@tweet.command("thread")
@click.argument("tweet_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def tweet_thread(ctx, tweet_id, cursor, verbose):
    """Get full thread context for a tweet."""
    c = get_client(ctx)

    def fmt(data):
        replies = data.get("replies", [])
        print_tweet_list(replies, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_tweet_thread(tweet_id, cursor), fmt)


@tweet.command("create")
@click.argument("text")
@click.option("--reply-to", default=None, help="Tweet ID to reply to")
@click.option("--quote", default=None, help="Tweet URL to quote")
@click.option("--community", default=None, help="Community ID")
@click.option("--note", is_flag=True, help="Enable >280 chars (Premium)")
@click.option("--media", multiple=True, help="Media IDs to attach")
@click.pass_context
def tweet_create(ctx, text, reply_to, quote, community, note, media):
    """Create a new tweet (requires login cookie)."""
    c = get_client(ctx)
    media_ids = list(media) if media else None

    def fmt(data):
        tid = data.get("tweet_id", "")
        click.echo(f"Tweet created: {tid}")

    run(ctx, lambda: c.create_tweet(text, reply_to, quote, community, note, media_ids), fmt)


@tweet.command("delete")
@click.argument("tweet_id")
@click.pass_context
def tweet_delete(ctx, tweet_id):
    """Delete a tweet (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Tweet {tweet_id} deleted")

    run(ctx, lambda: c.delete_tweet(tweet_id), fmt)


@tweet.command("like")
@click.argument("tweet_id")
@click.pass_context
def tweet_like(ctx, tweet_id):
    """Like a tweet (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Liked tweet {tweet_id}")

    run(ctx, lambda: c.like_tweet(tweet_id), fmt)


@tweet.command("unlike")
@click.argument("tweet_id")
@click.pass_context
def tweet_unlike(ctx, tweet_id):
    """Unlike a tweet (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Unliked tweet {tweet_id}")

    run(ctx, lambda: c.unlike_tweet(tweet_id), fmt)


@tweet.command("retweet")
@click.argument("tweet_id")
@click.pass_context
def tweet_retweet(ctx, tweet_id):
    """Retweet a tweet (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Retweeted tweet {tweet_id}")

    run(ctx, lambda: c.retweet(tweet_id), fmt)


# ═══════════════════════════════════════════════════════════
#  search
# ═══════════════════════════════════════════════════════════

@cli.command("search")
@click.argument("query")
@click.option("--type", "query_type", type=click.Choice(["Latest", "Top"]), default="Latest")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.option("--blipbird", is_flag=True, help="Use BLIPBIRD_API_KEY for one paid search page.")
@click.pass_context
def search(ctx, query, query_type, cursor, verbose, blipbird):
    """Advanced tweet search.

    Query examples:
      "AI" from:elonmusk since:2024-01-01
      #bitcoin min_faves:100
      to:username filter:media
    """

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        click.echo(f"\n{len(tweets)} results")
        print_pagination(data)

    if blipbird:
        run(ctx, lambda: blipbird_search(query, query_type, cursor), fmt)
    else:
        c = get_client(ctx)
        run(ctx, lambda: c.advanced_search(query, query_type, cursor), fmt)


# ═══════════════════════════════════════════════════════════
#  auth
# ═══════════════════════════════════════════════════════════

@cli.command("login")
@click.option("--username", prompt=True)
@click.option("--email", prompt=True)
@click.option("--password", prompt=True, hide_input=True)
@click.option("--proxy", prompt=True, help="Residential proxy http://user:pass@ip:port")
@click.option("--totp-secret", default=None, help="2FA TOTP secret")
@click.option("--save/--no-save", default=True, help="Save cookie to config")
@click.pass_context
def login(ctx, username, email, password, proxy, totp_secret, save):
    """Log in to get a login cookie for write operations."""
    c = get_client(ctx)

    def fmt(data):
        cookie = data.get("login_cookie", "")
        if save and cookie:
            cfg = load_config()
            cfg["login_cookie"] = cookie
            if proxy:
                cfg["proxy"] = proxy
            save_config(cfg)
            click.echo("Login successful! Cookie saved to config.")
        else:
            click.echo(f"Login cookie: {cookie}")

    run(ctx, lambda: c.login(username, email, password, proxy, totp_secret), fmt)


# ═══════════════════════════════════════════════════════════
#  account
# ═══════════════════════════════════════════════════════════

@cli.command("account")
@click.pass_context
def account(ctx):
    """Show account info (credits/balance)."""
    c = get_client(ctx)

    def fmt(data):
        credits = data.get("recharge_credits", 0)
        click.echo(f"Credits: {credits}")

    run(ctx, lambda: c.get_my_info(), fmt)


# ═══════════════════════════════════════════════════════════
#  dm
# ═══════════════════════════════════════════════════════════

@cli.command("dm")
@click.argument("user_id")
@click.argument("text")
@click.option("--media", multiple=True, help="Media IDs")
@click.option("--reply-to", default=None, help="Message ID to reply to")
@click.pass_context
def dm(ctx, user_id, text, media, reply_to):
    """Send a direct message (requires login cookie)."""
    c = get_client(ctx)
    media_ids = list(media) if media else None

    def fmt(data):
        mid = data.get("message_id", "")
        click.echo(f"DM sent: {mid}")

    run(ctx, lambda: c.send_dm(user_id, text, media_ids, reply_to), fmt)


# ═══════════════════════════════════════════════════════════
#  media
# ═══════════════════════════════════════════════════════════

@cli.command("upload")
@click.argument("file_path", type=click.Path(exists=True))
@click.option("--long-video", is_flag=True, help="Enable >2:20 video (Premium)")
@click.pass_context
def upload(ctx, file_path, long_video):
    """Upload media file, returns media_id for use in tweets."""
    c = get_client(ctx)

    def fmt(data):
        mid = data.get("media_id", "")
        click.echo(f"Media uploaded: {mid}")

    run(ctx, lambda: c.upload_media(file_path, long_video), fmt)


# ═══════════════════════════════════════════════════════════
#  profile
# ═══════════════════════════════════════════════════════════

@cli.group()
def profile():
    """Update your profile (requires login cookie)."""
    pass


@profile.command("update")
@click.option("--name", default=None, help="Display name (max 50)")
@click.option("--bio", "description", default=None, help="Bio (max 160)")
@click.option("--location", default=None, help="Location (max 30)")
@click.option("--url", default=None, help="Website URL")
@click.pass_context
def profile_update(ctx, name, description, location, url):
    """Update profile text fields."""
    c = get_client(ctx)

    def fmt(data):
        click.echo("Profile updated")

    run(ctx, lambda: c.update_profile(name, description, location, url), fmt)


@profile.command("avatar")
@click.argument("file_path", type=click.Path(exists=True))
@click.pass_context
def profile_avatar(ctx, file_path):
    """Update profile avatar (JPG/PNG, max 700KB)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo("Avatar updated")

    run(ctx, lambda: c.update_avatar(file_path), fmt)


@profile.command("banner")
@click.argument("file_path", type=click.Path(exists=True))
@click.pass_context
def profile_banner(ctx, file_path):
    """Update profile banner (JPG/PNG, max 2MB)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo("Banner updated")

    run(ctx, lambda: c.update_banner(file_path), fmt)


# ═══════════════════════════════════════════════════════════
#  trends
# ═══════════════════════════════════════════════════════════

@cli.command("trends")
@click.option("--woeid", default=1, type=int, help="Where On Earth ID (1=worldwide)")
@click.option("--count", default=30, type=int)
@click.pass_context
def trends(ctx, woeid, count):
    """Get trending topics."""
    c = get_client(ctx)

    def fmt(data):
        for t in data.get("trends", []):
            rank = t.get("rank", "")
            name = t.get("name", "")
            desc = t.get("meta_description", "")
            click.echo(f"#{rank} {name}  {desc}")

    run(ctx, lambda: c.get_trends(woeid, count), fmt)


# ═══════════════════════════════════════════════════════════
#  article
# ═══════════════════════════════════════════════════════════

@cli.command("article")
@click.argument("tweet_id")
@click.pass_context
def article(ctx, tweet_id):
    """Get a Twitter article by tweet ID."""
    c = get_client(ctx)

    def fmt(data):
        art = data.get("article", {})
        click.echo(f"Title: {art.get('title', '')}")
        click.echo(f"Author: @{art.get('author', {}).get('userName', '')}")
        click.echo(f"Likes: {art.get('likeCount', 0)} | Views: {art.get('viewCount', 0)}")
        click.echo()
        for block in art.get("contents", []):
            btype = block.get("type", "")
            if btype in ("unstyled", "header-one", "header-two", "header-three",
                          "unordered-list-item", "ordered-list-item", "markdown"):
                click.echo(block.get("text", ""))
            elif btype == "image":
                click.echo(f"[Image: {block.get('url', '')}]")
            elif btype == "divider":
                click.echo("---")

    run(ctx, lambda: c.get_article(tweet_id), fmt)


# ═══════════════════════════════════════════════════════════
#  space
# ═══════════════════════════════════════════════════════════

@cli.command("space")
@click.argument("space_id")
@click.pass_context
def space(ctx, space_id):
    """Get Twitter Space details."""
    c = get_client(ctx)

    def fmt(data):
        d = data.get("data", {})
        click.echo(f"Title: {d.get('title', '')}")
        click.echo(f"State: {d.get('state', '')}")
        creator = d.get("creator", {})
        click.echo(f"Creator: @{creator.get('userName', '')}")
        stats = d.get("stats", {})
        click.echo(f"Listeners: {stats.get('total_live_listeners', 0)} | "
                    f"Participants: {stats.get('total_participants', 0)}")

    run(ctx, lambda: c.get_space_detail(space_id), fmt)


# ═══════════════════════════════════════════════════════════
#  list
# ═══════════════════════════════════════════════════════════

@cli.group("list")
def list_cmd():
    """Twitter List operations."""
    pass


@list_cmd.command("followers")
@click.argument("list_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def list_followers(ctx, list_id, cursor, verbose):
    """Get followers of a list."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("followers", [])
        print_user_list(users, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_list_followers(list_id, cursor), fmt)


@list_cmd.command("members")
@click.argument("list_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def list_members(ctx, list_id, cursor, verbose):
    """Get members of a list."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("members", [])
        print_user_list(users, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_list_members(list_id, cursor), fmt)


@list_cmd.command("timeline")
@click.argument("list_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def list_timeline(ctx, list_id, cursor, verbose):
    """Get tweets from a list's timeline."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_list_timeline(list_id, cursor), fmt)


# ═══════════════════════════════════════════════════════════
#  community
# ═══════════════════════════════════════════════════════════

@cli.group()
def community():
    """Community operations."""
    pass


@community.command("info")
@click.argument("community_id")
@click.pass_context
def community_info(ctx, community_id):
    """Get community info."""
    c = get_client(ctx)

    def fmt(data):
        info = data.get("community_info", {})
        click.echo(f"{info.get('name', '')} [{community_id}]")
        click.echo(f"  {info.get('description', '')}")
        click.echo(f"  Members: {info.get('member_count', 0)} | Mods: {info.get('moderator_count', 0)}")
        rules = info.get("rules", [])
        if rules:
            click.echo("  Rules:")
            for r in rules:
                click.echo(f"    - {r.get('name', '')}: {r.get('description', '')}")

    run(ctx, lambda: c.get_community_info(community_id), fmt)


@community.command("tweets")
@click.argument("community_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def community_tweets(ctx, community_id, cursor, verbose):
    """Get tweets from a community."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_community_tweets(community_id, cursor), fmt)


@community.command("members")
@click.argument("community_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def community_members(ctx, community_id, cursor, verbose):
    """Get community members."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("members", [])
        print_user_list(users, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_community_members(community_id, cursor), fmt)


@community.command("moderators")
@click.argument("community_id")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def community_moderators(ctx, community_id, cursor, verbose):
    """Get community moderators."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("members", [])
        print_user_list(users, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.get_community_moderators(community_id, cursor), fmt)


@community.command("search")
@click.argument("query")
@click.option("--type", "query_type", type=click.Choice(["Latest", "Top"]), default="Latest")
@click.option("--cursor", default="")
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def community_search(ctx, query, query_type, cursor, verbose):
    """Search tweets across all communities."""
    c = get_client(ctx)

    def fmt(data):
        tweets = data.get("tweets", [])
        print_tweet_list(tweets, verbose=verbose)
        print_pagination(data)

    run(ctx, lambda: c.search_community_tweets(query, query_type, cursor), fmt)


@community.command("create")
@click.argument("name")
@click.argument("description")
@click.pass_context
def community_create(ctx, name, description):
    """Create a new community (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        cid = data.get("community_id", "")
        click.echo(f"Community created: {cid}")

    run(ctx, lambda: c.create_community(name, description), fmt)


@community.command("delete")
@click.argument("community_id")
@click.argument("community_name")
@click.pass_context
def community_delete(ctx, community_id, community_name):
    """Delete a community (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Community {community_id} deleted")

    run(ctx, lambda: c.delete_community(community_id, community_name), fmt)


@community.command("join")
@click.argument("community_id")
@click.pass_context
def community_join(ctx, community_id):
    """Join a community (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Joined community {community_id}")

    run(ctx, lambda: c.join_community(community_id), fmt)


@community.command("leave")
@click.argument("community_id")
@click.pass_context
def community_leave(ctx, community_id):
    """Leave a community (requires login cookie)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Left community {community_id}")

    run(ctx, lambda: c.leave_community(community_id), fmt)


# ═══════════════════════════════════════════════════════════
#  webhook
# ═══════════════════════════════════════════════════════════

@cli.group()
def webhook():
    """Webhook/filter rule management."""
    pass


@webhook.command("list")
@click.pass_context
def webhook_list(ctx):
    """List all webhook filter rules."""
    c = get_client(ctx)

    def fmt(data):
        rules = data.get("rules", [])
        if not rules:
            click.echo("No rules configured")
            return
        for r in rules:
            active = "active" if r.get("is_effect") else "inactive"
            click.echo(f"[{r.get('rule_id', '')}] {r.get('tag', '')} ({active})")
            click.echo(f"  Filter: {r.get('value', '')}")
            click.echo(f"  Interval: {r.get('interval_seconds', '')}s")

    run(ctx, lambda: c.get_webhook_rules(), fmt)


@webhook.command("add")
@click.argument("tag")
@click.argument("value")
@click.option("--interval", default=100, type=int, help="Polling interval in seconds (100-86400)")
@click.pass_context
def webhook_add(ctx, tag, value, interval):
    """Add a new webhook filter rule (created INACTIVE)."""
    c = get_client(ctx)

    def fmt(data):
        rid = data.get("rule_id", "")
        click.echo(f"Rule created: {rid} (inactive - use 'webhook activate' to enable)")

    run(ctx, lambda: c.add_webhook_rule(tag, value, interval), fmt)


@webhook.command("activate")
@click.argument("rule_id")
@click.argument("tag")
@click.argument("value")
@click.option("--interval", default=100, type=int)
@click.pass_context
def webhook_activate(ctx, rule_id, tag, value, interval):
    """Activate a webhook rule (all fields required for update)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Rule {rule_id} activated")

    run(ctx, lambda: c.update_webhook_rule(rule_id, tag, value, interval, is_effect=1), fmt)


@webhook.command("deactivate")
@click.argument("rule_id")
@click.argument("tag")
@click.argument("value")
@click.option("--interval", default=100, type=int)
@click.pass_context
def webhook_deactivate(ctx, rule_id, tag, value, interval):
    """Deactivate a webhook rule (all fields required for update)."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Rule {rule_id} deactivated")

    run(ctx, lambda: c.update_webhook_rule(rule_id, tag, value, interval, is_effect=0), fmt)


@webhook.command("delete")
@click.argument("rule_id")
@click.pass_context
def webhook_delete(ctx, rule_id):
    """Delete a webhook rule."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Rule {rule_id} deleted")

    run(ctx, lambda: c.delete_webhook_rule(rule_id), fmt)


# ═══════════════════════════════════════════════════════════
#  monitor
# ═══════════════════════════════════════════════════════════

@cli.group()
def monitor():
    """User tweet monitoring (stream)."""
    pass


@monitor.command("list")
@click.pass_context
def monitor_list(ctx):
    """List monitored users."""
    c = get_client(ctx)

    def fmt(data):
        users = data.get("data", [])
        if not users:
            click.echo("No monitored users")
            return
        for u in users:
            status = "active" if u.get("monitor_tweet_config_status") == 1 else "inactive"
            click.echo(f"@{u.get('x_user_screen_name', '')} ({u.get('x_user_name', '')}) [{status}]")
            click.echo(f"  ID: {u.get('id_for_user', '')} | Added: {u.get('created_at', '')}")

    run(ctx, lambda: c.get_monitored_users(), fmt)


@monitor.command("add")
@click.argument("username")
@click.pass_context
def monitor_add(ctx, username):
    """Start monitoring a user's tweets."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Now monitoring @{username}")

    run(ctx, lambda: c.add_monitor_user(username), fmt)


@monitor.command("remove")
@click.argument("id_for_user")
@click.pass_context
def monitor_remove(ctx, id_for_user):
    """Stop monitoring a user (use ID from 'monitor list')."""
    c = get_client(ctx)

    def fmt(data):
        click.echo(f"Removed monitor {id_for_user}")

    run(ctx, lambda: c.remove_monitor_user(id_for_user), fmt)


# ═══════════════════════════════════════════════════════════
#  REPL
# ═══════════════════════════════════════════════════════════

@cli.command("repl")
@click.pass_context
def repl(ctx):
    """Start an interactive REPL session.

    Enter commands without the 'twapi' prefix:
      > user info elonmusk
      > search "AI" --type Top
      > tweet like 123456
      > quit
    """
    click.echo("twapi REPL - type 'help' for commands, 'quit' to exit")
    while True:
        try:
            line = input("twapi> ").strip()
        except (EOFError, KeyboardInterrupt):
            click.echo()
            break
        if not line:
            continue
        if line in ("quit", "exit", "q"):
            break
        if line == "help":
            click.echo("Available commands: user, tweet, search, trends, dm, upload,")
            click.echo("  profile, webhook, monitor, community, list, account,")
            click.echo("  article, space, config, login")
            click.echo("Type '<command> --help' for details. 'quit' to exit.")
            continue
        try:
            args = shlex.split(line)
            # Propagate global flags from parent context
            parent_args = []
            if ctx.obj.get("json"):
                parent_args.append("--json")
            cli(parent_args + args, standalone_mode=False, obj=ctx.obj)
        except SystemExit:
            pass
        except click.exceptions.UsageError as e:
            click.echo(f"Usage error: {e}", err=True)
        except Exception as e:
            click.echo(f"Error: {e}", err=True)


# ═══════════════════════════════════════════════════════════
#  Entry point
# ═══════════════════════════════════════════════════════════

def main():
    cli()


if __name__ == "__main__":
    main()
