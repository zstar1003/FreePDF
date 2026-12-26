"""Bound service retries across the paragraph threads in one translation job."""

from email.utils import parsedate_to_datetime
import json
import math
import random
import threading
import time

import httpx
import requests


RETRY_LIMIT = 4
MAX_COOLDOWN = 180


class IncompleteTranslation(RuntimeError):
    """The provider returned an unusable response, which must not be cached."""


class TranslationTimeout(TimeoutError):
    """The translation service did not respond within the retry budget."""


def is_service_timeout(error):
    status = getattr(error, "status_code", None) or getattr(getattr(error, "response", None), "status_code", None)
    return (status in (408, 504, 522, 524)
            or isinstance(error, (TimeoutError, requests.Timeout, httpx.TimeoutException))
            or type(error).__name__ == "APITimeoutError")


def retry_delay(number, minimum=0):
    base = 3 * 2 ** (number - 1)
    return min(MAX_COOLDOWN, max(base, minimum) + random.uniform(0, base / 2))


def _retry_after(error):
    response = getattr(error, "response", None)
    value = getattr(response, "headers", {}).get("Retry-After")
    if not value:
        return 0
    try:
        seconds = float(value)
    except ValueError:
        try:
            seconds = parsedate_to_datetime(value).timestamp() - time.time()
        except (ValueError, TypeError, OverflowError, OSError):
            return 0
    return max(0, seconds) if math.isfinite(seconds) else 0


def classify_failure(error, service=None):
    """Return a safe user-facing reason and whether another request can help."""
    status = getattr(error, "status_code", None) or getattr(getattr(error, "response", None), "status_code", None)
    if getattr(error, "code", None) in ("insufficient_quota", "billing_hard_limit_reached"):
        return "翻译服务额度不足", False
    if status == 429:
        return "翻译服务限流", True
    if status in (408, 425, 500, 502, 503, 504, 520, 522, 524, 529):
        return f"翻译服务暂时不可用（HTTP {status}）", True
    if status in (401, 403):
        if service in ("bing", "google"):
            return f"{service.title()} 拒绝了翻译请求（HTTP {status}），请稍后再试", False
        return f"翻译服务拒绝访问，请检查密钥和权限（HTTP {status}）", False
    if isinstance(status, int) and status >= 400:
        return f"翻译请求被拒绝，请检查引擎配置（HTTP {status}）", False
    if isinstance(error, requests.exceptions.SSLError):
        return "无法验证翻译服务证书", False
    if is_service_timeout(error):
        return "翻译服务响应超时", True
    if isinstance(error, (ConnectionError, requests.ConnectionError, requests.exceptions.ChunkedEncodingError,
                          httpx.NetworkError, httpx.RemoteProtocolError)) or type(error).__name__ == "APIConnectionError":
        return "翻译服务连接中断", True
    if isinstance(error, (json.JSONDecodeError, IncompleteTranslation)):
        return "翻译服务返回内容不完整", True
    if isinstance(error, requests.RequestException):
        return "无法完成翻译服务请求", False
    return None, False


class ParagraphRequests:
    def __init__(self, emit, cancellation):
        self.emit = emit
        self.cancel = cancellation
        self.lock = threading.Lock()
        self.counts = {"active": 0, "finished": 0, "failed": 0}
        self.cooldown = self.next_slot = 0
        self.failure = None
        self.failure_type = RuntimeError

    def _start(self):
        # All threads, including newly queued paragraphs, observe the longest
        # cooldown. Reserve slots only at dispatch, so later 429s can extend it.
        while not self.cancel.is_set():
            with self.lock:
                if self.failure:
                    raise self.failure_type(self.failure)
                now = time.monotonic()
                delay = max(self.cooldown, self.next_slot) - now
                if delay <= 0:
                    if self.cooldown and now < self.cooldown + 5:
                        self.next_slot = now + random.uniform(.4, .8)
                    self.counts["active"] += 1
                    self.emit({"type": "request_started", **self.counts})
                    return
            self.cancel.wait(min(delay, .25))
        raise RuntimeError("翻译已停止")

    def run(self, request, service=None):
        for attempt in range(RETRY_LIMIT + 1):
            self._start()
            try:
                result = request()
            except Exception as error:
                reason, temporary = classify_failure(error, service)
                minimum = _retry_after(error) if temporary else 0
                with self.lock:
                    self.counts["active"] -= 1
                    self.counts["failed"] += 1
                    self.emit({"type": "request_failed", **self.counts})
                    if self.failure:
                        raise self.failure_type(self.failure) from None
                    if not temporary or attempt == RETRY_LIMIT or minimum > MAX_COOLDOWN:
                        if minimum > MAX_COOLDOWN:
                            reason = "服务要求等待超过 3 分钟，请稍后继续翻译"
                        elif temporary:
                            reason = f"{reason}，自动重试 {RETRY_LIMIT} 次后仍未恢复"
                        self.failure = reason or "段落翻译失败"
                        if is_service_timeout(error):
                            self.failure_type = TranslationTimeout
                        if reason:
                            raise self.failure_type(reason) from None
                        raise
                    delay = retry_delay(attempt + 1, minimum)
                    self.cooldown = max(self.cooldown, time.monotonic() + delay)
                    self.emit({"type": "retry_wait", "retry_at": self.cooldown,
                               "retry_reason": reason, "retry_number": attempt + 1,
                               "retry_limit": RETRY_LIMIT, **self.counts})
            else:
                with self.lock:
                    self.counts["active"] -= 1
                    self.counts["finished"] += 1
                    self.emit({"type": "request_finished", **self.counts})
                return result
