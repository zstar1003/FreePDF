"""Offline service failures at the same paragraph boundary as pdf2zh."""

from concurrent.futures import ThreadPoolExecutor
from email.utils import formatdate
import threading
import time

import httpx
import pytest
import requests

from utils import translation_retry as retry


def service_error(status, after=None):
    response = requests.Response()
    response.status_code = status
    if after is not None:
        response.headers['Retry-After'] = after
    return requests.HTTPError('private fragment', response=response)


@pytest.mark.parametrize('after', ['26', 'date'])
def test_provider_wait_is_respected_and_stoppable(after):
    if after == 'date':
        after = formatdate(time.time() + 35, usegmt=True)
    events = []
    cancel = threading.Event()
    def emit(event):
        events.append(event)
        if event['type'] == 'retry_wait':
            cancel.set()

    worker = retry.ParagraphRequests(emit, cancel)
    def limited():
        raise service_error(429, after)

    with pytest.raises(RuntimeError, match='停止'):
        worker.run(limited)
    assert events[-1]['retry_at'] - time.monotonic() >= 25
    assert 'private fragment' not in str(events)
    assert len([e for e in events if e['type']=='request_started']) == 1


@pytest.mark.parametrize('error', [service_error(401), service_error(400), service_error(403),
                                   ValueError('invalid model'), PermissionError('read only'),
                                   requests.exceptions.SSLError('certificate failure')])
def test_configuration_or_file_errors_do_not_retry(error):
    events = []
    def invalid():
        raise error
    with pytest.raises((RuntimeError, ValueError, PermissionError)):
        retry.ParagraphRequests(events.append, threading.Event()).run(invalid)
    assert [e['type'] for e in events] == ['request_started', 'request_failed']


def test_retry_exhaustion_is_bounded_without_publishing_payload(monkeypatch):
    monkeypatch.setattr(retry, 'retry_delay', lambda *args: .001)
    events = []
    def busy():
        raise service_error(503)
    with pytest.raises(RuntimeError, match='重试') as caught:
        retry.ParagraphRequests(events.append, threading.Event()).run(busy)
    assert 'private fragment' not in str(caught.value)
    assert sum(e['type']=='request_started' for e in events) == 5
    assert events[-1]['active'] == 0 and events[-1]['finished'] == 0


@pytest.mark.parametrize('error', [requests.ReadTimeout(), httpx.ReadTimeout('text'), service_error(504)])
def test_timeout_remains_identifiable_when_queued_paragraphs_stop(error, monkeypatch):
    monkeypatch.setattr(retry, 'retry_delay', lambda *args: 0)
    worker = retry.ParagraphRequests(lambda event: None, threading.Event())
    def slow():
        raise error
    with pytest.raises(retry.TranslationTimeout):
        worker.run(slow)
    with pytest.raises(retry.TranslationTimeout):
        worker.run(lambda: pytest.fail('queued requests must stop'))


def test_concurrent_paragraphs_share_cooldown_and_restart_at_distinct_times(monkeypatch):
    monkeypatch.setattr(retry, 'retry_delay', lambda *args: .1)
    paused = threading.Event()
    starts = []
    def emit(event):
        if event['type'] == 'retry_wait':
            paused.set()
    worker = retry.ParagraphRequests(emit, threading.Event())
    def request():
        starts.append(time.monotonic())
        if len(starts)==1:
            raise httpx.ReadTimeout('timed out')
        return '译文'
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(worker.run, request)
        assert paused.wait(1)
        second = pool.submit(worker.run, request)
        assert first.result(timeout=3) == second.result(timeout=3) == '译文'
    assert len(starts)==3 and starts[1]-starts[0] >= .09
    assert starts[2]-starts[1] >= .25
