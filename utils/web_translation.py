"""Shared HTTP settings and uncached connectivity checks for pdf2zh web engines."""

import re
import time

from utils.diagnostics import get_logger
from utils.translation_retry import IncompleteTranslation, classify_failure


_SAMPLES = {
    "en": "Good morning.",
    "zh": "早上好。",
    "zh-TW": "早安，祝你順心。",
    "ja": "おはようございます。",
    "ko": "안녕하세요.",
}
_log = get_logger("translation.http")


def configure_web_translator(translator, *, probe=False):
    service = translator.name
    session = translator.session
    if service == "bing":
        # pdf2zh 1.9.11 adds a stale Edge suffix only on POST. Apply the
        # bing-translate-api v4.3.1 fix consistently to setup and translation.
        agent = re.sub(r"\s+Edg/[\d.]+(?=\s|$)", "", translator.headers["User-Agent"])
        translator.headers["User-Agent"] = session.headers["User-Agent"] = agent

    send = session.request

    def request(method, url, **kwargs):
        phase = "setup" if service == "bing" and method.upper() == "GET" else "translate"
        kwargs.setdefault("timeout", (3, 6) if probe else (10, 35))
        start = time.monotonic()
        status = "cancelled"
        try:
            response = send(method, url, **kwargs)
        except Exception as error:
            status = type(error).__name__
            raise
        else:
            status = response.status_code
            return response
        finally:
            # URLs, headers, bodies and exception strings can contain private data.
            _log.info("service=%s probe=%s phase=%s status=%s elapsed_ms=%d",
                      service, probe, phase, status, (time.monotonic() - start) * 1000)

    session.request = request


def checked_translation(fetch, text):
    """Validate before pdf2zh writes a paragraph to its persistent cache."""
    try:
        result = fetch(text)
    except (IndexError, KeyError, TypeError, AttributeError) as error:
        raise IncompleteTranslation() from error
    if result == "IRREPARABLE TRANSLATION ERROR":
        raise RuntimeError("翻译服务拒绝了当前段落，请检查翻译语言和引擎配置")
    if not isinstance(result, str) or not result.strip():
        raise IncompleteTranslation()
    return result


def probe_translation(service, lang_in, lang_out):
    """Exercise the selected language pair once without reading or writing the cache."""
    try:
        from pdf2zh.translator import BingTranslator, GoogleTranslator

        engine = {"bing": BingTranslator, "google": GoogleTranslator}[service]
        translator = engine(lang_in, lang_out, None, ignore_cache=True)
        with translator.session:
            configure_web_translator(translator, probe=True)
            checked_translation(translator.do_translate, _SAMPLES[lang_in])
    except Exception as error:
        reason, _ = classify_failure(error, service)
        _log.warning("service=%s probe=failed error=%s", service, type(error).__name__)
        return False, reason or f"{service.title()} 试译失败，请检查翻译语言和引擎配置"
    return True, f"{service.title()} 试译成功！"
