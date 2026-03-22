import asyncio
import os
import time
from dataclasses import dataclass

from dotenv import load_dotenv
from telethon import TelegramClient, events


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return int(value)


def _csv_set(name: str) -> set[str]:
    raw = os.getenv(name, "")
    items = []
    for part in raw.split(","):
        part = part.strip()
        if part:
            items.append(part.lstrip("@"))
    return set(items)


def _normalize_phone(raw: str | None) -> str | None:
    if raw is None:
        return None
    value = raw.strip()
    if not value:
        return None
    value = value.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if value.startswith("00"):
        value = "+" + value[2:]
    if value.startswith("+"):
        digits = "".join(ch for ch in value[1:] if ch.isdigit())
        return "+" + digits if digits else None
    digits = "".join(ch for ch in value if ch.isdigit())
    return digits or None


def _looks_like_e164(phone: str) -> bool:
    if not phone.startswith("+"):
        return False
    digits = phone[1:]
    return digits.isdigit() and 8 <= len(digits) <= 15


@dataclass(frozen=True)
class Config:
    api_id: int
    api_hash: str
    phone: str | None
    reply_text: str
    cooldown_seconds: int
    private_only: bool
    allowlist_usernames: set[str]
    blocklist_usernames: set[str]


def load_config() -> Config:
    load_dotenv()

    api_id_raw = os.getenv("TG_API_ID", "").strip()
    api_hash = os.getenv("TG_API_HASH", "").strip()
    if not api_id_raw or not api_hash:
        raise SystemExit(
            "Missing TG_API_ID / TG_API_HASH. Create .env from .env.example and fill them in."
        )

    return Config(
        api_id=int(api_id_raw),
        api_hash=api_hash,
        phone=_normalize_phone(os.getenv("TG_PHONE")),
        reply_text=(os.getenv("AUTO_REPLY_TEXT") or "Hi! This is an auto-reply.").strip(),
        cooldown_seconds=_env_int("AUTO_REPLY_COOLDOWN_SECONDS", 3600),
        private_only=_env_bool("AUTO_REPLY_PRIVATE_ONLY", True),
        allowlist_usernames=_csv_set("ALLOWLIST_USERNAMES"),
        blocklist_usernames=_csv_set("BLOCKLIST_USERNAMES"),
    )


async def main() -> None:
    cfg = load_config()

    # Session file will be created locally (tg_autoreply.session) after first login.
    client = TelegramClient("tg_autoreply", cfg.api_id, cfg.api_hash)

    # Per-chat cooldown so we don't reply repeatedly to the same person.
    last_replied_at: dict[int, float] = {}

    @client.on(events.NewMessage(incoming=True))
    async def handler(event: events.NewMessage.Event) -> None:
        if cfg.private_only and not event.is_private:
            return

        sender = await event.get_sender()
        if getattr(sender, "bot", False):
            return
        username = (getattr(sender, "username", None) or "").strip()
        username_key = username.lstrip("@")

        if cfg.allowlist_usernames and username_key not in cfg.allowlist_usernames:
            return
        if username_key and username_key in cfg.blocklist_usernames:
            return

        chat = await event.get_chat()
        chat_id = getattr(chat, "id", None)
        if chat_id is None:
            return

        now = time.time()
        last = last_replied_at.get(chat_id, 0.0)
        if now - last < cfg.cooldown_seconds:
            return

        # Avoid replying to service messages and empty messages.
        text = (event.raw_text or "").strip()
        if not text:
            return

        last_replied_at[chat_id] = now
        await event.reply(cfg.reply_text)

    phone = cfg.phone if (cfg.phone and _looks_like_e164(cfg.phone)) else None
    if cfg.phone and phone is None:
        print("TG_PHONE looks invalid. Leave TG_PHONE empty or set like +15551234567 (E.164).")
    await client.start(phone=phone) if phone else await client.start()
    me = await client.get_me()
    me_username = getattr(me, "username", None)
    who = f"@{me_username}" if me_username else (getattr(me, "first_name", "") or "account")
    print(f"Auto-reply is running for {who}. Press Ctrl+C to stop.")

    try:
        await client.run_until_disconnected()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    asyncio.run(main())
