"""HTTP client for TwitterAPI.io."""
import json
import os
import sys

import requests

from .config import get_api_key, get_login_cookie, get_proxy

BASE_URL = "https://api.twitterapi.io"


class APIError(Exception):
    def __init__(self, status_code, error_code, message):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        super().__init__(f"[{status_code}] Error {error_code}: {message}")


def blipbird_search(query, query_type, cursor):
    """Fetch one search page without using the TwitterAPI.io client or credentials."""
    key = os.environ.get("BLIPBIRD_API_KEY", "").strip()
    if not key:
        raise APIError(401, 401, "Set BLIPBIRD_API_KEY to use search --blipbird.")
    params = {"query": query, "queryType": query_type}
    if cursor:
        params["cursor"] = cursor
    try:
        resp = requests.get(
            "https://api.blipbird.com/twitter/tweet/advanced_search",
            params=params, headers={"x-api-key": key}, timeout=20, allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise APIError(503, 503, "Blipbird search request failed.") from exc
    if resp.status_code != 200:
        raise APIError(resp.status_code, resp.status_code, f"Blipbird search returned HTTP {resp.status_code}.")
    try:
        data = resp.json()
    except ValueError as exc:
        raise APIError(502, 502, "Blipbird search returned invalid JSON.") from exc
    if (not isinstance(data, dict) or data.get("status") in ("error", "failed")
            or not isinstance(data.get("tweets"), list)
            or not all(isinstance(t, dict) for t in data["tweets"])
            or (data.get("has_next_page") and not data.get("next_cursor"))):
        raise APIError(502, 502, "Blipbird search returned an invalid page.")
    return data


class Client:
    def __init__(self, api_key=None, login_cookie=None, proxy=None):
        self.api_key = api_key or get_api_key()
        self.login_cookie = login_cookie or get_login_cookie()
        self.proxy = proxy or get_proxy()
        self.session = requests.Session()
        if self.api_key:
            self.session.headers["x-api-key"] = self.api_key

    def _handle_response(self, resp):
        if resp.status_code >= 400:
            try:
                data = resp.json()
                raise APIError(resp.status_code, data.get("error", 0), data.get("message", resp.text))
            except (json.JSONDecodeError, KeyError):
                raise APIError(resp.status_code, 0, resp.text)
        data = resp.json()
        if data.get("status") == "error" or data.get("status") == "failed":
            raise APIError(200, 0, data.get("msg", data.get("message", "Unknown error")))
        return data

    def get(self, path, params=None):
        url = BASE_URL + path
        resp = self.session.get(url, params=params)
        return self._handle_response(resp)

    def post(self, path, json_data=None):
        url = BASE_URL + path
        resp = self.session.post(url, json=json_data)
        return self._handle_response(resp)

    def patch(self, path, json_data=None):
        url = BASE_URL + path
        resp = self.session.patch(url, json=json_data)
        return self._handle_response(resp)

    def delete(self, path, json_data=None):
        url = BASE_URL + path
        resp = self.session.delete(url, json=json_data)
        return self._handle_response(resp)

    def post_multipart(self, path, files=None, data=None):
        url = BASE_URL + path
        resp = self.session.post(url, files=files, data=data)
        return self._handle_response(resp)

    def patch_multipart(self, path, files=None, data=None):
        url = BASE_URL + path
        resp = self.session.patch(url, files=files, data=data)
        return self._handle_response(resp)

    def _auth_body(self, extra=None):
        """Build a request body with login_cookies and proxy."""
        body = {}
        if self.login_cookie:
            body["login_cookies"] = self.login_cookie
        if self.proxy:
            body["proxy"] = self.proxy
        if extra:
            body.update(extra)
        return body

    # ── User Read ─────────────────────────────────────────

    def get_user_info(self, username):
        return self.get("/twitter/user/info", {"userName": username})

    def get_user_about(self, username):
        return self.get("/twitter/user_about", {"userName": username})

    def get_user_followers(self, username, cursor="", page_size=200):
        params = {"userName": username, "cursor": cursor}
        if page_size != 200:
            params["pageSize"] = page_size
        return self.get("/twitter/user/followers", params)

    def get_user_followings(self, username, cursor="", page_size=200):
        params = {"userName": username, "cursor": cursor}
        if page_size != 200:
            params["pageSize"] = page_size
        return self.get("/twitter/user/followings", params)

    def get_user_verified_followers(self, user_id, cursor=""):
        return self.get("/twitter/user/verifiedFollowers", {"user_id": user_id, "cursor": cursor})

    def get_user_last_tweets(self, user_name=None, user_id=None, cursor="", include_replies=False):
        params = {"cursor": cursor, "includeReplies": str(include_replies).lower()}
        if user_id:
            params["userId"] = user_id
        elif user_name:
            params["userName"] = user_name
        return self.get("/twitter/user/last_tweets", params)

    def get_user_mentions(self, username, cursor="", since_time=None, until_time=None):
        params = {"userName": username, "cursor": cursor}
        if since_time:
            params["sinceTime"] = since_time
        if until_time:
            params["untilTime"] = until_time
        return self.get("/twitter/user/mentions", params)

    def get_user_timeline(self, user_id, cursor="", include_replies=False, include_parent=False):
        params = {"userId": user_id, "cursor": cursor,
                  "includeReplies": str(include_replies).lower(),
                  "includeParentTweet": str(include_parent).lower()}
        return self.get("/twitter/user/tweet_timeline", params)

    def search_users(self, query, cursor=""):
        return self.get("/twitter/user/search", {"query": query, "cursor": cursor})

    def check_follow_relationship(self, source, target):
        return self.get("/twitter/user/check_follow_relationship",
                        {"source_user_name": source, "target_user_name": target})

    def batch_get_users_by_ids(self, user_ids):
        return self.get("/twitter/user/batch_info_by_ids", {"userIds": user_ids})

    # ── Tweet Read ────────────────────────────────────────

    def get_tweets_by_ids(self, tweet_ids):
        return self.get("/twitter/tweets", {"tweet_ids": tweet_ids})

    def get_tweet_replies(self, tweet_id, cursor="", since_time=None, until_time=None):
        params = {"tweetId": tweet_id, "cursor": cursor}
        if since_time:
            params["sinceTime"] = since_time
        if until_time:
            params["untilTime"] = until_time
        return self.get("/twitter/tweet/replies", params)

    def get_tweet_replies_v2(self, tweet_id, cursor="", query_type="Relevance"):
        return self.get("/twitter/tweet/replies/v2",
                        {"tweetId": tweet_id, "cursor": cursor, "queryType": query_type})

    def get_tweet_quotes(self, tweet_id, cursor="", since_time=None, until_time=None, include_replies=True):
        params = {"tweetId": tweet_id, "cursor": cursor,
                  "includeReplies": str(include_replies).lower()}
        if since_time:
            params["sinceTime"] = since_time
        if until_time:
            params["untilTime"] = until_time
        return self.get("/twitter/tweet/quotes", params)

    def get_tweet_retweeters(self, tweet_id, cursor=""):
        return self.get("/twitter/tweet/retweeters", {"tweetId": tweet_id, "cursor": cursor})

    def get_tweet_thread(self, tweet_id, cursor=""):
        return self.get("/twitter/tweet/thread_context", {"tweetId": tweet_id, "cursor": cursor})

    def advanced_search(self, query, query_type="Latest", cursor=""):
        return self.get("/twitter/tweet/advanced_search",
                        {"query": query, "queryType": query_type, "cursor": cursor})

    # ── Tweet Write ───────────────────────────────────────

    def create_tweet(self, text, reply_to=None, attachment_url=None, community_id=None,
                     is_note=False, media_ids=None):
        body = self._auth_body({"tweet_text": text})
        if reply_to:
            body["reply_to_tweet_id"] = reply_to
        if attachment_url:
            body["attachment_url"] = attachment_url
        if community_id:
            body["community_id"] = community_id
        if is_note:
            body["is_note_tweet"] = True
        if media_ids:
            body["media_ids"] = media_ids
        return self.post("/twitter/create_tweet_v2", body)

    def delete_tweet(self, tweet_id):
        return self.post("/twitter/delete_tweet_v2", self._auth_body({"tweet_id": tweet_id}))

    def like_tweet(self, tweet_id):
        return self.post("/twitter/like_tweet_v2", self._auth_body({"tweet_id": tweet_id}))

    def unlike_tweet(self, tweet_id):
        return self.post("/twitter/unlike_tweet_v2", self._auth_body({"tweet_id": tweet_id}))

    def retweet(self, tweet_id):
        return self.post("/twitter/retweet_tweet_v2", self._auth_body({"tweet_id": tweet_id}))

    # ── User Write ────────────────────────────────────────

    def follow_user(self, user_id):
        return self.post("/twitter/follow_user_v2", self._auth_body({"user_id": user_id}))

    def unfollow_user(self, user_id):
        return self.post("/twitter/unfollow_user_v2", self._auth_body({"user_id": user_id}))

    # ── Auth ──────────────────────────────────────────────

    def login(self, username, email, password, proxy, totp_secret=None):
        body = {"user_name": username, "email": email, "password": password, "proxy": proxy}
        if totp_secret:
            body["totp_secret"] = totp_secret
        return self.post("/twitter/user_login_v2", body)

    # ── DM ────────────────────────────────────────────────

    def send_dm(self, user_id, text, media_ids=None, reply_to_message_id=None):
        body = self._auth_body({"user_id": user_id, "text": text})
        if media_ids:
            body["media_ids"] = media_ids
        if reply_to_message_id:
            body["reply_to_message_id"] = reply_to_message_id
        return self.post("/twitter/send_dm_to_user", body)

    # ── Media ─────────────────────────────────────────────

    def upload_media(self, file_path, is_long_video=False):
        data = {}
        if self.login_cookie:
            data["login_cookies"] = self.login_cookie
        if self.proxy:
            data["proxy"] = self.proxy
        if is_long_video:
            data["is_long_video"] = "true"
        with open(file_path, "rb") as f:
            files = {"file": f}
            return self.post_multipart("/twitter/upload_media_v2", files=files, data=data)

    # ── Profile ───────────────────────────────────────────

    def update_profile(self, name=None, description=None, location=None, url=None):
        body = self._auth_body()
        if name is not None:
            body["name"] = name
        if description is not None:
            body["description"] = description
        if location is not None:
            body["location"] = location
        if url is not None:
            body["url"] = url
        return self.patch("/twitter/update_profile_v2", body)

    def update_avatar(self, file_path):
        data = {}
        if self.login_cookie:
            data["login_cookies"] = self.login_cookie
        if self.proxy:
            data["proxy"] = self.proxy
        with open(file_path, "rb") as f:
            files = {"file": f}
            return self.patch_multipart("/twitter/update_avatar_v2", files=files, data=data)

    def update_banner(self, file_path):
        data = {}
        if self.login_cookie:
            data["login_cookies"] = self.login_cookie
        if self.proxy:
            data["proxy"] = self.proxy
        with open(file_path, "rb") as f:
            files = {"file": f}
            return self.patch_multipart("/twitter/update_banner_v2", files=files, data=data)

    # ── Trends ────────────────────────────────────────────

    def get_trends(self, woeid=1, count=30):
        return self.get("/twitter/trends", {"woeid": woeid, "count": count})

    # ── Article ───────────────────────────────────────────

    def get_article(self, tweet_id):
        return self.get("/twitter/article", {"tweet_id": tweet_id})

    # ── Space ─────────────────────────────────────────────

    def get_space_detail(self, space_id):
        return self.get("/twitter/spaces/detail", {"space_id": space_id})

    # ── List ──────────────────────────────────────────────

    def get_list_followers(self, list_id, cursor=""):
        return self.get("/twitter/list/followers", {"list_id": list_id, "cursor": cursor})

    def get_list_members(self, list_id, cursor=""):
        return self.get("/twitter/list/members", {"list_id": list_id, "cursor": cursor})

    def get_list_timeline(self, list_id, cursor=""):
        return self.get("/twitter/list/tweets_timeline", {"listId": list_id, "cursor": cursor})

    # ── Community ─────────────────────────────────────────

    def get_community_info(self, community_id):
        return self.get("/twitter/community/info", {"community_id": community_id})

    def get_community_tweets(self, community_id, cursor=""):
        return self.get("/twitter/community/tweets", {"community_id": community_id, "cursor": cursor})

    def get_community_members(self, community_id, cursor=""):
        return self.get("/twitter/community/members", {"community_id": community_id, "cursor": cursor})

    def get_community_moderators(self, community_id, cursor=""):
        return self.get("/twitter/community/moderators", {"community_id": community_id, "cursor": cursor})

    def search_community_tweets(self, query, query_type="Latest", cursor=""):
        return self.get("/twitter/community/get_tweets_from_all_community",
                        {"query": query, "queryType": query_type, "cursor": cursor})

    def create_community(self, name, description):
        return self.post("/twitter/create_community_v2",
                         self._auth_body({"name": name, "description": description}))

    def delete_community(self, community_id, community_name):
        return self.post("/twitter/delete_community_v2",
                         self._auth_body({"community_id": community_id, "community_name": community_name}))

    def join_community(self, community_id):
        return self.post("/twitter/join_community_v2", self._auth_body({"community_id": community_id}))

    def leave_community(self, community_id):
        return self.post("/twitter/leave_community_v2", self._auth_body({"community_id": community_id}))

    # ── Account ───────────────────────────────────────────

    def get_my_info(self):
        return self.get("/oapi/my/info")

    # ── Webhook / Filter Rules ────────────────────────────

    def get_webhook_rules(self):
        return self.get("/oapi/tweet_filter/get_rules")

    def add_webhook_rule(self, tag, value, interval_seconds):
        return self.post("/oapi/tweet_filter/add_rule",
                         {"tag": tag, "value": value, "interval_seconds": interval_seconds})

    def update_webhook_rule(self, rule_id, tag, value, interval_seconds, is_effect=0):
        return self.post("/oapi/tweet_filter/update_rule",
                         {"rule_id": rule_id, "tag": tag, "value": value,
                          "interval_seconds": interval_seconds, "is_effect": is_effect})

    def delete_webhook_rule(self, rule_id):
        return self.delete("/oapi/tweet_filter/delete_rule", {"rule_id": rule_id})

    # ── Monitor ───────────────────────────────────────────

    def add_monitor_user(self, username):
        return self.post("/oapi/x_user_stream/add_user_to_monitor_tweet", {"x_user_name": username})

    def remove_monitor_user(self, id_for_user):
        return self.post("/oapi/x_user_stream/remove_user_to_monitor_tweet", {"id_for_user": id_for_user})

    def get_monitored_users(self):
        return self.get("/oapi/x_user_stream/get_user_to_monitor_tweet")
