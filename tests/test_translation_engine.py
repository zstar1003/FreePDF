"""Verify the upstream engine in its own process, as it loads before Qt at startup."""
from pathlib import Path
import importlib.metadata
import os
import subprocess
import sys


def _exercise_engine(directory):
    # Qt and ONNX carry native dependencies on Windows. Keep this exercise in
    # the same import order as the application, independent of GUI test order.
    from pdf2zh.high_level import translate
    from pdf2zh.doclayout import OnnxModel
    from pdf2zh.config import ConfigManager
    from pdf2zh.translator import GoogleTranslator
    import pymupdf
    from unittest.mock import patch
    from utils.pdf_export import export_pdf
    from utils.translation_engine import translate_preserving_source
    root=Path(__file__).resolve().parent.parent
    font=str(root/'fonts/SourceHanSerifCN-Regular.ttf')
    translated_text='这是新版翻译引擎的验证结果。'
    calls=[]
    def offline_translate(self,text):
        calls.append(text)
        return translated_text
    path=directory/'engine.pdf'
    with pymupdf.open() as doc:
        page=doc.new_page()
        page.insert_textbox(pymupdf.Rect(72,100,480,300),'This scientific paper presents a new research method. The translation keeps the original document layout and mathematics.',fontsize=16)
        doc.save(path)
    before=path.read_bytes()
    path.chmod(0o444)
    with patch.object(ConfigManager,'get',side_effect=lambda key,default=None:font if key=='NOTO_FONT_PATH' else default), patch.object(GoogleTranslator,'do_translate',offline_translate):
        result=translate_preserving_source(translate,str(path),dict(output=str(directory),lang_in='en',lang_out='zh',service='google',thread=1,
                         model=OnnxModel(str(root/'models/doclayout_yolo_docstructbench_imgsz1024.onnx')),
                         ignore_cache=True))
    # Exercise the application's real parameter preparation and automatic dual
    # export too, with the same preloaded engine/model as normal startup.
    import json
    data=directory/'data';data.mkdir()
    settings={'translation':{'service':'google','lang_in':'en','lang_out':'zh','envs':{}},'save_dual_file':True}
    (data/'pdf2zh_config.json').write_text(json.dumps(settings),'utf-8')
    from utils.incremental_translation import run_translation_job
    import threading
    job=dict(input_file=str(path),preview_dir=str(directory/'previews'),lang_in='en',lang_out='zh',service='google',
             envs={},threads=1,pages='',save_dual_file=True,font=font,
             model_path=str(root/'models/doclayout_yolo_docstructbench_imgsz1024.onnx'))
    with patch.object(ConfigManager,'get',side_effect=lambda key,default=None:font if key=='NOTO_FONT_PATH' else default), patch.object(ConfigManager,'set') as set_font, patch.object(GoogleTranslator,'do_translate',offline_translate):
        events=[]
        run_translation_job(job,events.append,threading.Event())
        assert events[-1]['type']=='completed',events
        assert any(event['type']=='checkpoint' for event in events)
        assert any(event['type']=='request_finished' for event in events)
        set_font.assert_called_with('NOTO_FONT_PATH',Path(font).as_posix())
    with pymupdf.open(result[0][1]) as saved_dual:
        assert saved_dual.page_count==1 and saved_dual[0].rect.width>saved_dual[0].rect.height
        assert 'scientific' in saved_dual[0].get_text() and '验证结果' in saved_dual[0].get_text()
    assert path.read_bytes()==before
    path.chmod(0o666)
    assert importlib.metadata.version('pdf2zh')=='1.9.11'
    assert calls
    mono,dual=result[0]
    assert Path(mono).is_file() and Path(dual).is_file()
    with pymupdf.open(mono) as doc:
        assert doc.page_count==1
        assert '验证结果' in doc[0].get_text()
    destination=directory/'wide.pdf'
    export_pdf(path,mono,destination)
    with pymupdf.open(destination) as doc:
        assert doc.page_count==1
        assert doc[0].rect.width>doc[0].rect.height
        assert 'scientific' in doc[0].get_text() and '验证结果' in doc[0].get_text()


def _exercise_bing_recovery(directory):
    import json
    import threading
    import time
    from unittest.mock import patch

    from pdf2zh.cache import db
    import pymupdf
    import requests
    from utils.incremental_translation import run_translation_job

    assert Path(db.database).is_relative_to(directory)
    root = Path(__file__).resolve().parent.parent
    path = directory / 'bing.pdf'
    with pymupdf.open() as doc:
        doc.new_page().insert_textbox(
            pymupdf.Rect(72, 100, 480, 300),
            'This private manuscript presents a new research method. '
            'The translation keeps the original document layout and mathematics.',
            fontsize=16,
        )
        doc.save(path)
    job = dict(input_file=str(path), preview_dir=str(directory / 'previews'),
               lang_in='en', lang_out='zh', service='bing', envs={}, threads=4,
               font=str(root / 'fonts/SourceHanSerifCN-Regular.ttf'),
               model_path=str(root / 'models/doclayout_yolo_docstructbench_imgsz1024.onnx'))

    # Keep the real Bing session, response parsing, and cache. Intercept only
    # the prepared HTTP requests, including the initial session lookup.
    calls = []
    replies = iter([
        (429, {'message': 'raw-bing-rate-limit'}),
        (200, [{'translations': [], 'message': 'raw-bing-malformed'}]),
        (200, [{'translations': [{'text': '重试成功。'}]}]),
    ])

    def send(adapter, request, **kwargs):
        calls.append((request.method, kwargs.get('timeout')))
        assert 'Edg/' not in request.headers['User-Agent']
        if len(calls) == 1:
            raise requests.Timeout('raw-bing-timeout')
        response = requests.Response()
        response.url = request.url
        response.request = request
        if request.method == 'GET':
            response.status_code = 200
            response._content = (b'"ig":"raw-bing-id" data-iid="test" '
                                 b'params_AbusePreventionHelper = [0,"fixture",0]')
        else:
            response.status_code, reply = next(replies)
            response._content = json.dumps(reply).encode()
        return response

    events = []
    with patch.object(requests.adapters.HTTPAdapter, 'send', send), patch('utils.translation_retry.retry_delay', return_value=.05):
        run_translation_job(job, lambda event: events.append((time.monotonic(), event)), threading.Event())

    kinds = [event['type'] for _, event in events]
    assert kinds[-1] == 'completed' and 'failed' not in kinds and 'stopped' not in kinds, (kinds, calls)
    assert {method for method, _ in calls} == {'GET', 'POST'}, (kinds, calls)
    for method, timeout in calls:
        limits = timeout if isinstance(timeout, tuple) else (timeout,)
        assert all(isinstance(t, (int, float)) and 0 < t < 120 for t in limits), (method, timeout)

    retries = [(at, event) for at, event in events if event['type'] == 'retry_wait']
    assert [event['retry_number'] for _, event in retries] == [1, 2, 3]
    for at, event in retries:
        assert event['retry_limit'] == 4 and 0 < event['retry_at'] - at < 120
        assert any('\u4e00' <= c <= '\u9fff' for c in event['retry_reason'])
        assert all(raw not in str(event) for raw in ('raw-bing-', 'bing.com', 'private manuscript'))
    checkpoint, = [event for _, event in events if event['type'] == 'checkpoint']
    assert checkpoint['completed_pages'] == [0]
    for file in (checkpoint['preview_path'], events[-1][1]['path']):
        with pymupdf.open(file) as doc:
            assert '重试成功' in doc[0].get_text()


def _exercise_web_requests(directory):
    import json
    import threading
    from unittest.mock import patch
    from urllib.parse import parse_qs

    import pytest
    import requests
    from pdfminer.pdfinterp import PDFResourceManager
    from pdf2zh import high_level
    from utils.incremental_translation import _translation_engine

    calls = []
    status = 200
    result = '正常译文'

    def send(adapter, request, **kwargs):
        calls.append(request)
        assert kwargs['timeout'][1] < 120
        response = requests.Response()
        response.url = request.url
        response.request = request
        response.status_code = 200
        if request.method == 'GET':
            response._content = (b'"ig":"private-id" data-iid="test" '
                                 b'params_AbusePreventionHelper = [0,"fixture",0]')
        else:
            response.status_code = status
            response._content = json.dumps([{'translations': [{'text': result}]}]).encode()
        return response

    def page(service='bing'):
        return high_level.TranslateConverter(PDFResourceManager(), lang_in='en', lang_out='zh',
                                             service=service, thread=4)

    events = []
    cancel = threading.Event()
    with patch.object(requests.adapters.HTTPAdapter, 'send', send), \
            patch('utils.incremental_translation.monotonic', return_value=100) as now, \
            _translation_engine(events.append, cancel, False):
        first = page()
        assert first.thread == 1 and page('google').thread == 4
        assert first.translator.translate('One.') == result
        assert all('Edg/' not in r.headers['User-Agent'] for r in calls)
        assert calls[0].headers['User-Agent'] == calls[1].headers['User-Agent']
        with patch.object(cancel, 'wait', return_value=False) as wait:
            assert first.translator.translate('One.') == result
            wait.assert_not_called()
            assert len(calls) == 2
            now.return_value += .25
            assert page().translator.translate('Two.') == result
            wait.assert_called_once_with(.75)
        now.return_value += 2
        status = 403
        with pytest.raises(RuntimeError) as caught:
            first.translator.translate('Three.')
        message = str(caught.value)
        assert 'Bing' in message and '403' in message
        assert '密钥' not in message and 'private-id' not in message
        with pytest.raises(RuntimeError, match='403'):
            first.translator.translate('Queued after failure.')
        assert not any(e['type'] == 'retry_wait' for e in events)
        assert all('bing.com/' in r.url for r in calls)
        assert sum(r.method == 'POST' for r in calls) == 3

    status = 200
    calls.clear()
    with patch.object(requests.adapters.HTTPAdapter, 'send', send), \
            patch('utils.incremental_translation.monotonic', return_value=100), \
            _translation_engine(events.append, cancel, False):
        translator = page().translator
        assert translator.translate('Four.') == result
        with patch.object(cancel, 'wait', return_value=True), pytest.raises(RuntimeError, match='停止'):
            translator.translate('Stopped while waiting.')
        assert len(calls) == 2

    from utils.web_translation import probe_translation
    with patch.object(requests.adapters.HTTPAdapter, 'send', send):
        for status, result, expected in [(200, '你好', True), (403, '拒绝', False), (200, '  ', False)]:
            calls.clear()
            ok, message = probe_translation('bing', 'ja', 'zh')
            assert ok is expected, message
            assert [r.method for r in calls] == ['GET', 'POST']
            assert all('Edg/' not in r.headers['User-Agent'] for r in calls)
            data = parse_qs(calls[1].body)
            assert data['fromLang'] == ['ja'] and data['to'] == ['zh-Hans']
            assert 'private-id' not in message and '密钥' not in message
            if status == 403:
                assert '403' in message


def _exercise_openai(directory):
    import threading
    from unittest.mock import patch
    import httpx
    from pdfminer.pdfinterp import PDFResourceManager
    from pdf2zh import high_level
    from utils.incremental_translation import _translation_engine

    calls = []
    def send(client, request, **kwargs):
        calls.append(request)
        assert 0 < request.extensions['timeout']['read'] < 120
        if len(calls) == 1:
            return httpx.Response(429, request=request, json={'error': {'message': 'busy'}})
        if len(calls) == 2:
            return httpx.Response(200, request=request, json={'choices': [{'message': {'content': '译文'}}]})
        return httpx.Response(429, request=request, json={'error': {'code':'insufficient_quota', 'message':'private'}})

    events = []
    with _translation_engine(events.append, threading.Event(), False), patch.object(httpx.Client, 'send', send), \
            patch('utils.translation_retry.retry_delay', return_value=.01):
        translator = high_level.TranslateConverter(PDFResourceManager(), lang_in='en', lang_out='zh',
                                                   service='openai', envs={'OPENAI_API_KEY':'offline-test'}).translator
        assert translator.translate('hello') == '译文'
        assert sum(e['type'] == 'retry_wait' for e in events) == 1
        try:
            translator.translate('second')
        except RuntimeError as error:
            assert '额度' in str(error) and 'private' not in str(error)
        else:
            raise AssertionError('Expected a permanent quota failure')
    assert len(calls) == 3
    assert sum(e['type'] == 'retry_wait' for e in events) == 1


def _run_isolated(tmp_path, scenario):
    root=Path(__file__).resolve().parent.parent
    env = dict(os.environ, FREEPDF_DATA_DIR=str(tmp_path / 'data'))
    result=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(tmp_path),scenario],
                          cwd=root,env=env,capture_output=True,text=True,timeout=90)
    assert result.returncode==0,result.stdout+'\n'+result.stderr


def test_latest_upstream_engine_produces_local_translation_and_wide_export(tmp_path):
    _run_isolated(tmp_path, 'google')


def test_bing_job_recovers_from_timeout_rate_limit_and_malformed_response(tmp_path):
    _run_isolated(tmp_path, 'bing')


def test_bing_pacing_cache_and_real_connection_test(tmp_path):
    _run_isolated(tmp_path, 'web')


def test_openai_limit_uses_visible_retry_and_quota_fails_immediately(tmp_path):
    _run_isolated(tmp_path, 'openai')


if __name__=='__main__':
    from unittest.mock import patch
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    exercise = {'google': _exercise_engine, 'bing': _exercise_bing_recovery,
                'web': _exercise_web_requests, 'openai': _exercise_openai}[sys.argv[2]]
    # pdf2zh creates a persistent database at import time, even for ignore_cache=True.
    directory = Path(sys.argv[1])
    expand = os.path.expanduser
    with patch('os.path.expanduser', side_effect=lambda p: str(directory) if p == '~' else expand(p)), \
            patch.object(Path, 'home', return_value=directory):
        exercise(directory)
