"""Push channel for event-driven alarms: Telegram when TELEGRAM_TOKEN and TELEGRAM_USERID are set, otherwise in-app only."""
import os
import threading

import httpx


def telegram_enabled() -> bool:
    return bool(os.getenv("TELEGRAM_TOKEN") and os.getenv("TELEGRAM_USERID"))


def send_telegram(text: str) -> str:
    """Fire-and-forget; returns the channel label recorded with the notification."""
    if not telegram_enabled():
        return "In-app (Telegram not configured)"

    def _send():
        try:
            httpx.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage", timeout=10,
                       json={"chat_id": os.environ["TELEGRAM_USERID"], "text": text})
        except Exception:  # noqa: BLE001  an alarm must never fail because the push channel is down
            pass

    threading.Thread(target=_send, daemon=True).start()
    return "Telegram + in-app"
