"""Run the real settings dialog without sending document text to the network."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDesktopServices, QTextDocument
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QLabel, QLineEdit

from ui import components
from utils.web_translation import configure_web_translator


@pytest.mark.parametrize('service,ok', [('bing', False), ('google', True)])
def test_web_test_uses_current_language_pair_and_displays_probe_result(
        app, monkeypatch, tmp_path, service, ok):
    monkeypatch.setenv('FREEPDF_DATA_DIR', str(tmp_path))
    dialog = components.TranslationConfigDialog()
    dialog.show()
    dialog.service_combo.setCurrentIndex(dialog.service_combo.findData(service))
    dialog.lang_in_combo.setCurrentText('日语')
    dialog.lang_out_combo.setCurrentText('韩语')
    message = '试译成功' if ok else 'Bing 拒绝了翻译请求（HTTP 403）'
    check = Mock(return_value=(ok, message))
    monkeypatch.setattr(components, 'probe_translation', check)
    monkeypatch.setattr(components.requests, 'get', Mock(side_effect=AssertionError))
    monkeypatch.setattr(components.threading, 'Thread',
                        lambda target, **kwargs: SimpleNamespace(start=target))
    success, failure = Mock(), Mock()
    monkeypatch.setattr(components.QMessageBox, 'information', success)
    monkeypatch.setattr(components.QMessageBox, 'critical', failure)
    dialog.trans_test_btn.click()
    check.assert_called_once_with(service, 'ja', 'ko')
    assert message in (success if ok else failure).call_args.args[-1]
    (failure if ok else success).assert_not_called()
    assert dialog.trans_test_btn.isEnabled()
    assert dialog.service_combo.currentData() == service
    dialog.close()
    dialog.deleteLater()


def test_clicks_are_not_duplicated_and_old_results_are_ignored(app, monkeypatch, tmp_path):
    monkeypatch.setenv('FREEPDF_DATA_DIR', str(tmp_path))
    dialog = components.TranslationConfigDialog()
    dialog.show()
    dialog.service_combo.setCurrentIndex(dialog.service_combo.findData('bing'))
    pending = []
    monkeypatch.setattr(components.threading, 'Thread',
                        lambda target, **kwargs: SimpleNamespace(start=lambda: pending.append(target)))
    check = Mock(return_value=(True, 'Bing 试译成功！'))
    monkeypatch.setattr(components, 'probe_translation', check)
    success = Mock()
    monkeypatch.setattr(components.QMessageBox, 'information', success)
    dialog.trans_test_btn.click()
    dialog.trans_test_btn.click()
    assert len(pending) == 1
    dialog.service_combo.setCurrentIndex(dialog.service_combo.findData('google'))
    pending.pop()()
    success.assert_not_called()
    assert dialog.trans_test_btn.isEnabled()
    dialog.close()
    dialog.deleteLater()


def test_silicon_invite_opens_only_on_click_and_saved_ids_are_unchanged(app, monkeypatch, tmp_path):
    import json

    monkeypatch.setenv('FREEPDF_DATA_DIR', str(tmp_path))
    opened = Mock(return_value=True)
    monkeypatch.setattr(QDesktopServices, 'openUrl', opened)
    dialog = components.TranslationConfigDialog()
    dialog.show()
    engines = dialog.service_combo
    assert [engines.itemData(i) for i in range(engines.count())] == [
        'bing', 'google', 'silicon', 'ollama', '自定义']
    assert engines.currentData() == 'bing'
    assert not dialog.findChildren(QLabel, 'siliconInvite')
    engines.setCurrentIndex(engines.findData('silicon'))
    dialog.qa_service_combo.setCurrentIndex(dialog.qa_service_combo.findData('silicon'))
    app.processEvents()
    links = dialog.findChildren(QLabel, 'siliconInvite')
    assert len(links) == 2
    opened.assert_not_called()
    for link in links:
        label = QTextDocument()
        label.setHtml(link.text())
        assert link.isVisible() and label.toPlainText() == '获取 API Key'
        QTest.mouseClick(link, Qt.MouseButton.LeftButton, pos=link.rect().center())
    assert [call.args[0].toString() for call in opened.call_args_list] == [
        'https://cloud.siliconflow.cn/i/bjDoFhPf'] * 2
    assert dialog.silicon_api_key.echoMode() == QLineEdit.EchoMode.Password
    assert dialog.qa_silicon_api_key.echoMode() == QLineEdit.EchoMode.Password
    assert dialog.silicon_model.text() == 'tencent/Hunyuan-MT-7B'
    assert dialog.qa_silicon_model.text() == ''
    dialog.silicon_model.setText('existing-model')
    dialog.silicon_api_key.setText('test-translation')
    dialog.qa_silicon_api_key.setText('test-qa')
    dialog.save_config()
    saved = json.loads((tmp_path/'pdf2zh_config.json').read_text('utf-8'))
    assert saved['translation']['service'] == saved['qa_engine']['service'] == 'silicon'
    assert 'bjDoFhPf' not in str(saved)
    dialog.close()
    dialog.deleteLater()
    loaded = components.TranslationConfigDialog()
    loaded.show()
    assert loaded.silicon_model.text() == 'existing-model'
    assert loaded.service_combo.currentText() == '硅基流动'
    for combo in (loaded.service_combo, loaded.qa_service_combo):
        combo.setCurrentIndex(0)
        combo.setCurrentIndex(combo.findData('silicon'))
    assert loaded.silicon_model.text() == 'existing-model'
    assert loaded.silicon_api_key.text() == 'test-translation'
    assert loaded.qa_silicon_api_key.text() == 'test-qa'
    loaded.close()
    loaded.deleteLater()
    assert opened.call_count == 2


def test_log_records_phase_and_status_only(caplog):
    import logging
    import requests

    with requests.Session() as session:
        engine = SimpleNamespace(name='bing', session=session, headers={'User-Agent': 'Agent Edg/131.0'})
        session.request = Mock(side_effect=[
            SimpleNamespace(status_code=200), SimpleNamespace(status_code=403),
            requests.Timeout('private-error'),
        ])
        configure_web_translator(engine)
        with caplog.at_level(logging.INFO, logger='freepdf.translation.http'):
            session.get('https://example.com/private-id')
            session.post('https://example.com/private-id', data={'text': 'private-text'})
            with pytest.raises(requests.Timeout):
                session.get('https://example.com/private-id')
    assert 'phase=setup status=200' in caplog.text
    assert 'phase=translate status=403' in caplog.text
    assert 'phase=setup status=Timeout' in caplog.text
    assert 'private-' not in caplog.text
