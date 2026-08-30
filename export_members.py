#!/usr/bin/env python3
"""Export usernames of members of a Telegram chat you already belong to.

Bots cannot list all group members (Telegram Bot API limitation). This script
uses a user account that is already in the chat and asks Telegram for the
participant list. It does not join chats and does not collect phone numbers.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import sys
from typing import Any

from telethon import TelegramClient
from telethon.errors import ChannelPrivateError, ChatAdminRequiredError
from telethon.tl.types import User


def env_credentials() -> tuple[int, str]:
    raw_id = os.environ.get("TELEGRAM_API_ID", "").strip()
    api_hash = os.environ.get("TELEGRAM_API_HASH", "").strip()
    if not raw_id or not api_hash:
        sys.exit(
            "Set TELEGRAM_API_ID and TELEGRAM_API_HASH "
            "(https://my.telegram.org/apps)."
        )
    try:
        return int(raw_id), api_hash
    except ValueError:
        sys.exit("TELEGRAM_API_ID must be an integer.")


def parse_chat(value: str) -> str | int:
    value = value.strip()
    if value.startswith("-") and value[1:].isdigit():
        return int(value)
    if value.isdigit():
        return int(value)
    return value


def member_row(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
    }


async def collect_members(
    client: TelegramClient,
    chat: str | int,
    include_bots: bool,
) -> list[dict[str, Any]]:
    try:
        entity = await client.get_entity(chat)
    except (ChannelPrivateError, ValueError) as exc:
        raise SystemExit(
            "Cannot access this chat. Join it with the same account first, "
            f"then retry. ({exc})"
        ) from exc

    members: list[dict[str, Any]] = []
    seen: set[int] = set()
    try:
        async for user in client.iter_participants(entity):
            if not isinstance(user, User) or user.deleted:
                continue
            if user.bot and not include_bots:
                continue
            if user.id in seen:
                continue
            seen.add(user.id)
            members.append(member_row(user))
    except ChatAdminRequiredError as exc:
        raise SystemExit(
            "Telegram refused the member list for this chat "
            "(typical for broadcast channels unless you are an admin)."
        ) from exc
    except ChannelPrivateError as exc:
        raise SystemExit(
            "This chat is private and the logged-in account is not a member."
        ) from exc

    members.sort(key=lambda row: (row["username"] is None, row["username"] or "", row["id"]))
    return members


def write_output(path: str, members: list[dict[str, Any]]) -> None:
    if path.endswith(".csv"):
        with open(path, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["id", "username", "first_name", "last_name"],
            )
            writer.writeheader()
            writer.writerows(members)
        return

    with open(path, "w", encoding="utf-8") as handle:
        json.dump(members, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


async def async_main(args: argparse.Namespace) -> None:
    api_id, api_hash = env_credentials()
    client = TelegramClient("member_export", api_id, api_hash)
    await client.start()
    try:
        members = await collect_members(
            client,
            parse_chat(args.chat),
            include_bots=args.include_bots,
        )
    finally:
        await client.disconnect()

    write_output(args.out, members)
    with_username = sum(1 for row in members if row["username"])
    print(
        f"Wrote {len(members)} members ({with_username} with @username) to {args.out}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Export usernames from a Telegram chat the logged-in account "
            "already belongs to."
        )
    )
    parser.add_argument(
        "--chat",
        required=True,
        help="Chat username (@group), numeric id, or t.me link you already joined",
    )
    parser.add_argument(
        "--out",
        default="members.json",
        help="Output file (.json or .csv). Default: members.json",
    )
    parser.add_argument(
        "--include-bots",
        action="store_true",
        help="Also include bot accounts",
    )
    return parser


def main() -> None:
    asyncio.run(async_main(build_parser().parse_args()))


if __name__ == "__main__":
    main()
