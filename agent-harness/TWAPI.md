# TWAPI - TwitterAPI.io CLI Harness SOP

## Architecture Analysis

### Service Overview
TwitterAPI.io is a third-party REST API proxy for Twitter/X. It provides:
- **Read endpoints** (GET): User profiles, tweets, search, trends, lists, communities, spaces, articles
- **Write endpoints** (POST/PATCH): Tweet CRUD, like/unlike, follow/unfollow, DM, profile updates, community management
- **Webhook/Monitor endpoints**: Tweet filter rules, user tweet monitoring streams

### Authentication Model
1. **API Key** (`x-api-key` header): Required for ALL requests. Obtained from twitterapi.io dashboard.
2. **Login Cookie** (body field): Required for write operations. Obtained via `/twitter/user_login_v2`.
3. **Proxy** (body field): Required for write operations. Must be a residential proxy.

### Data Model
- **UserInfo**: Profile data (id, userName, name, followers, following, bio, etc.)
- **Tweet**: Tweet data (id, text, author, engagement metrics, entities, quoted/retweeted tweets)
- **Standard Response**: `{ status, msg/message, data/tweets/users/... }`
- **Pagination**: `has_next_page` + `next_cursor` pattern across all list endpoints

### API URL Structure
| Prefix | Domain |
|--------|--------|
| `/twitter/user/` | User read operations |
| `/twitter/tweet/` | Tweet read operations |
| `/twitter/*_v2` | Authenticated write operations |
| `/oapi/tweet_filter/` | Webhook filter rules |
| `/oapi/x_user_stream/` | User monitoring |
| `/oapi/my/` | Account management |

## Command Map

| CLI Command | API Endpoint | Method |
|-------------|-------------|--------|
| `user info` | `/twitter/user/info` | GET |
| `user about` | `/twitter/user_about` | GET |
| `user followers` | `/twitter/user/followers` | GET |
| `user following` | `/twitter/user/followings` | GET |
| `user verified-followers` | `/twitter/user/verifiedFollowers` | GET |
| `user tweets` | `/twitter/user/last_tweets` | GET |
| `user timeline` | `/twitter/user/tweet_timeline` | GET |
| `user mentions` | `/twitter/user/mentions` | GET |
| `user search` | `/twitter/user/search` | GET |
| `user relationship` | `/twitter/user/check_follow_relationship` | GET |
| `user batch` | `/twitter/user/batch_info_by_ids` | GET |
| `user follow` | `/twitter/follow_user_v2` | POST |
| `user unfollow` | `/twitter/unfollow_user_v2` | POST |
| `tweet get` | `/twitter/tweets` | GET |
| `tweet replies` | `/twitter/tweet/replies` | GET |
| `tweet replies-v2` | `/twitter/tweet/replies/v2` | GET |
| `tweet quotes` | `/twitter/tweet/quotes` | GET |
| `tweet retweeters` | `/twitter/tweet/retweeters` | GET |
| `tweet thread` | `/twitter/tweet/thread_context` | GET |
| `tweet create` | `/twitter/create_tweet_v2` | POST |
| `tweet delete` | `/twitter/delete_tweet_v2` | POST |
| `tweet like` | `/twitter/like_tweet_v2` | POST |
| `tweet unlike` | `/twitter/unlike_tweet_v2` | POST |
| `tweet retweet` | `/twitter/retweet_tweet_v2` | POST |
| `search` | `/twitter/tweet/advanced_search` | GET |
| `trends` | `/twitter/trends` | GET |
| `dm` | `/twitter/send_dm_to_user` | POST |
| `upload` | `/twitter/upload_media_v2` | POST |
| `profile update` | `/twitter/update_profile_v2` | PATCH |
| `profile avatar` | `/twitter/update_avatar_v2` | PATCH |
| `profile banner` | `/twitter/update_banner_v2` | PATCH |
| `webhook list` | `/oapi/tweet_filter/get_rules` | GET |
| `webhook add` | `/oapi/tweet_filter/add_rule` | POST |
| `webhook activate/deactivate` | `/oapi/tweet_filter/update_rule` | POST |
| `webhook delete` | `/oapi/tweet_filter/delete_rule` | DELETE |
| `monitor list` | `/oapi/x_user_stream/get_user_to_monitor_tweet` | GET |
| `monitor add` | `/oapi/x_user_stream/add_user_to_monitor_tweet` | POST |
| `monitor remove` | `/oapi/x_user_stream/remove_user_to_monitor_tweet` | POST |
| `community info` | `/twitter/community/info` | GET |
| `community tweets` | `/twitter/community/tweets` | GET |
| `community members` | `/twitter/community/members` | GET |
| `community moderators` | `/twitter/community/moderators` | GET |
| `community search` | `/twitter/community/get_tweets_from_all_community` | GET |
| `community create` | `/twitter/create_community_v2` | POST |
| `community delete` | `/twitter/delete_community_v2` | POST |
| `community join` | `/twitter/join_community_v2` | POST |
| `community leave` | `/twitter/leave_community_v2` | POST |
| `list followers` | `/twitter/list/followers` | GET |
| `list members` | `/twitter/list/members` | GET |
| `list timeline` | `/twitter/list/tweets_timeline` | GET |
| `account` | `/oapi/my/info` | GET |
| `article` | `/twitter/article` | GET |
| `space` | `/twitter/spaces/detail` | GET |
| `login` | `/twitter/user_login_v2` | POST |

## Known API Quirks
- `has_next_page` may return `true` when no more data exists
- Webhook rules are inactive by default; must call update_rule to activate
- Login cookies only work with `_v2` endpoints
- Some responses use `msg`, others `message`
- Article endpoint returns `"failed"` instead of `"error"` on failure
- Update webhook rule requires ALL fields (no partial updates)
- Delete webhook rule uses DELETE method but with JSON body
