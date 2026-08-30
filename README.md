# Telegram: usernames of chat members

Telegram does **not** let a bot download the full member list of a group.
That is an official Bot API limit, not a missing library call.

If you need usernames of people in a chat, there are two legitimate options.
Both require that **you already belong to the chat** (or admin it). This
repo does not join chats for you and does not collect phone numbers.

## 1. User account (this script) — closest to a full list

Use the same account you already use in the chat. Telegram will return
participants the same way the official app shows them.

1. Create an app at [https://my.telegram.org/apps](https://my.telegram.org/apps)
   and copy `api_id` / `api_hash`.
2. Install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Export members of a chat you are already in:

```bash
export TELEGRAM_API_ID=123456
export TELEGRAM_API_HASH=your_hash
python export_members.py --chat @your_group --out members.json
```

The first run asks for the phone number and login code of **your** account
(same as logging into Telegram). A local `member_export.session` file is
created so later runs are non-interactive.

`--chat` accepts `@username`, a numeric chat id, or a `t.me/...` link for a
chat the account has already joined.

CSV:

```bash
python export_members.py --chat @your_group --out members.csv
```

### What you will not get

- Users without a public `@username` — `username` will be `null`. Many
  people only have a display name.
- Members who hid themselves from the member list.
- Almost all subscribers of a **broadcast channel** (not a group), unless
  you are an admin; Telegram does not expose channel subscriber lists.
- Members of chats you are **not** in. The script will fail instead of
  trying to bypass access.

Very large groups may also return a truncated list: that is Telegram’s
limit, not something this script can override.

## 2. Bot API — admins and people who talk

A bot can:

| Method | Result |
| --- | --- |
| `getChatAdministrators` | Usernames of admins/creators only |
| `getChatMember` | One user, if you already know their id |
| `getChatMemberCount` | Count, not names |
| Incoming `message` updates | Username of whoever just wrote |

It **cannot** call “list every member”. The practical bot pattern is to
record `from.username` as people send messages.

Example (admins only):

```bash
curl "https://api.telegram.org/bot<TOKEN>/getChatAdministrators?chat_id=@your_group"
```

## Rules

Use this only for chats you administer or otherwise have a right to process.
Mass harvesting of other communities for spam or profiling is against
[Telegram’s Terms](https://telegram.org/tos) and may be illegal under
privacy law (for example GDPR).
